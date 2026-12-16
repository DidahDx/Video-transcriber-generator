import json
import wave
from pathlib import Path

import pytest

from transcriber.cli import main
from transcriber.cli.parser import parse_arguments
from transcriber.cli.pipeline import recognition_settings


def test_default_recognition_model_is_multilingual_medium():
    assert parse_arguments(["recording.wav"]).model == "medium"


def test_song_profile_keeps_low_confidence_vocals_without_changing_speech_defaults():
    song = recognition_settings(
        parse_arguments(["recording.wav", "--song", "--hotwords", "Nakuru, Kisumu"])
    )
    speech = recognition_settings(parse_arguments(["recording.wav"]))
    assert song.hotwords == "Nakuru, Kisumu"
    assert speech.hotwords is None
    assert not song.song_silence_guard
    with pytest.raises(SystemExit):
        parse_arguments(["recording.wav", "--song-silence-guard"])
    assert song.song and not song.vad
    assert not speech.song and speech.vad


def test_missing_file_message_has_recovery_and_no_traceback(capsys, tmp_path):
    code = main([str(tmp_path / "missing.wav"), "--quiet"])
    captured = capsys.readouterr()
    assert code == 2
    assert "FILE_NOT_FOUND" in captured.err
    assert "Next:" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_credential_error_redacts_secret_even_in_json(capsys):
    code = main(
        ["https://user:private-token@example.com/a.wav", "--quiet", "--error-format", "json"]
    )
    captured = capsys.readouterr()
    error = json.loads(captured.err)
    assert code == 2
    assert error["code"] == "URL_INVALID"
    assert "private-token" not in captured.err


@pytest.mark.parametrize(
    "value",
    [
        r"https\://www\.youtube.com/watch\\?v\\=test-video",
        r"https://www.youtube.com/watch\?v\=test-video",
    ],
)
def test_escaped_http_urls_get_copy_instructions(value, capsys):
    code = main([value, "--audio-only", "--quiet", "--error-format", "json"])
    captured = capsys.readouterr()
    error = json.loads(captured.err)
    assert code == 2
    assert error["code"] == "URL_ESCAPED"
    assert "address bar" in error["action"]
    assert value not in captured.err


@pytest.mark.parametrize("reduce_rumble", [False, True])
def test_silent_file_cli_exports_and_emits_parseable_progress(tmp_path, capsys, reduce_rumble):
    source = tmp_path / "silent.wav"
    with wave.open(str(source), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\0\0" * 16000)
    destination = tmp_path / "results"
    flags = ["--reduce-rumble", "--start-seconds", "0.2"] if reduce_rumble else []
    assert main([source.as_uri(), "-o", str(destination), "--progress", "json", *flags]) == 0
    captured = capsys.readouterr()
    events = [json.loads(line) for line in captured.err.splitlines()]
    assert any(event.get("stage") == "completed" for event in events)
    assert len(captured.out.splitlines()) == 4
    result = json.loads(
        next(destination.glob("transcript_*_local_silent_audio-asr_r*.json")).read_text()
    )
    assert result["segments"] == []
    assert result["engine"]["inference_skipped"] is True
    if reduce_rumble:
        assert any(event.get("stage") == "enhancing_audio" for event in events)
        assert result["audio"]["enhancement"]["preset"] == "reduce_rumble"
        assert result["audio"]["selected_signal"]["signal_statistics_basis"] == (
            "rumble_filtered_mono_16khz_pcm"
        )
    else:
        assert "enhancement" not in result["audio"]
    assert result["warnings"]
    assert result["source"]["provider"] == "local"
    assert result["source"]["id"] == "silent"
    assert result["generation"]["method"] == "audio-asr"
    assert result["generation"]["audio_transcribed"] is False
    assert result["run"]["output_stem"] in captured.out


@pytest.mark.parametrize(
    "arguments",
    [
        ["--max-duration", "nan"],
        ["--max-download-mb", "-1"],
        ["--audio-stream", "-1"],
        ["--formats", "html"],
        ["--youtube-captions", "--reduce-rumble"],
    ],
)
def test_bad_cli_settings_exit_as_usage_errors(arguments):
    with pytest.raises(SystemExit) as caught:
        parse_arguments(["file.wav", *arguments])
    assert caught.value.code == 2


def test_supplied_text_alignment_keeps_untimed_lines_and_skips_whisper(
    tmp_path, wav_file, monkeypatch, capsys
):
    from types import SimpleNamespace

    import numpy as np

    reference = tmp_path / "known.txt"
    reference.write_text("A!\nΩ\n", encoding="utf-8")

    def unexpected_asr(*args):
        raise AssertionError("Known-text alignment must not invoke Whisper")

    def emissions(audio, selected):
        scores = np.log(np.array([[0.95, 0.02, 0.03], [0.02, 0.02, 0.96], [0.96, 0.02, 0.02]]))
        return scores, selected.start + np.arange(3) * 320 + 200

    monkeypatch.setattr("transcriber.cli.pipeline.transcribe_audio", unexpected_asr)
    monkeypatch.setattr(
        "transcriber.alignment.service.load_acoustic_model",
        lambda *args: SimpleNamespace(vocab={"<pad>": 0, "|": 1, "A": 2}, emissions=emissions),
    )
    options = [
        str(wav_file),
        "--align-text",
        str(reference),
        "--start-seconds",
        "1",
        "--end-seconds",
        "2",
        "--output-dir",
        str(tmp_path / "result"),
        "--quiet",
    ]
    assert main(options) == 0
    paths = [Path(path) for path in capsys.readouterr().out.splitlines()]
    data = json.loads(next(path for path in paths if path.suffix == ".json").read_text())
    assert data["generation"]["method"] == "text-aligned"
    assert data["generation"]["audio_transcribed"] is False
    assert data["caption_intervals"] is None
    assert data["text"] == "A!\nΩ"
    assert len(data["segments"]) == 1 and data["segments"][0]["start"] > 1
    assert data["alignment"]["lines"][1] == {"text": "Ω", "start": None, "end": None}
    assert "[untimed] Ω" in next(path for path in paths if path.suffix == ".txt").read_text()
    assert (
        "Ω"
        not in next(path for path in paths if path.suffix == ".srt").read_text().splitlines()[-2]
    )
