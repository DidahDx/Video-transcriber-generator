import json
import wave

import pytest

from transcriber.cli import main
from transcriber.cli.parser import parse_arguments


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


def test_silent_file_cli_exports_and_emits_parseable_progress(tmp_path, capsys):
    source = tmp_path / "silent.wav"
    with wave.open(str(source), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\0\0" * 16000)
    destination = tmp_path / "results"
    assert main([source.as_uri(), "-o", str(destination), "--progress", "json"]) == 0
    captured = capsys.readouterr()
    events = [json.loads(line) for line in captured.err.splitlines()]
    assert any(event.get("stage") == "completed" for event in events)
    assert len(captured.out.splitlines()) == 4
    result = json.loads(
        next(destination.glob("transcript_*_local_silent_audio-asr_r*.json")).read_text()
    )
    assert result["segments"] == []
    assert result["engine"]["inference_skipped"] is True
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
    ],
)
def test_bad_cli_settings_exit_as_usage_errors(arguments):
    with pytest.raises(SystemExit) as caught:
        parse_arguments(["file.wav", *arguments])
    assert caught.value.code == 2
