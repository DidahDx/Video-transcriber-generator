import base64
import io
import json
import sys
import wave
from unittest.mock import Mock

import pytest

from transcriber.agent import runner
from transcriber.cli import main
from transcriber.cli.parser import parse_arguments
from transcriber.errors import TranscriptionError
from transcriber.exporting.verify import verify_bundle
from transcriber.providers import vault
from transcriber.providers.gemini import client, constants
from transcriber.providers.gemini.response import parse_response
from transcriber.transcripts.loading import load_transcript

KEY = b"synthetic-provider-value"


def response():
    content = {
        "type": "text",
        "text": "Héllo, world!",
        "annotations": [
            {
                "type": "word_info",
                "text": "Héllo",
                "start_offset": "0.1s",
                "end_offset": "0.4s",
                "language_code": "en",
            },
            {"type": "word_info", "text": "world", "start_offset": "0.5s", "end_offset": "0.9s"},
        ],
    }
    return {"status": "completed", "steps": [{"type": "model_output", "content": [content]}]}


@pytest.fixture
def transport(monkeypatch):
    store = Mock()
    store.exists.return_value = True
    store.read.return_value = KEY
    monkeypatch.setattr(vault.native, "backend", lambda: store)
    connection = Mock()
    reply = connection.getresponse.return_value
    reply.status = 200
    reply.read.return_value = json.dumps(response()).encode()
    monkeypatch.setattr(client, "HTTPSConnection", lambda *a, **kw: connection)
    return connection


@pytest.mark.parametrize("agent", [False, True])
def test_verified_hosted_export(agent, transport, tmp_path, wav_file, monkeypatch, capsys):
    prompts = []

    def review(description):
        prompts.append(description)
        transport.request.assert_not_called()
        return True

    monkeypatch.setattr("transcriber.providers.gemini.review.review", review)
    args = [
        "--provider",
        "gemini",
        "--profile",
        "work",
        "--start-seconds",
        "1",
        "--end-seconds",
        "2",
        "--language",
        "en",
        "-o",
        str(tmp_path),
        str(wav_file),
    ]
    if agent:
        monkeypatch.setattr(sys, "argv", ["transcribe", *args])
        assert runner.main() == 0
    else:
        assert main(args) == 0
    output, err = capsys.readouterr()
    assert KEY.decode() not in output + err
    assert len(prompts) == 1 and "Estimated paid cost" in prompts[0]
    assert "work" in prompts[0] and "1.000–2.000" in prompts[0]
    transport.request.assert_called_once()
    call = transport.request.call_args
    assert call.args == ("POST", constants.PATH)
    assert call.kwargs["headers"]["x-goog-api-key"] == KEY
    payload = json.loads(call.kwargs["body"])
    assert payload["store"] is False
    assert payload["model"] == constants.MODEL
    cfg = payload["generation_config"]["transcription_config"]
    assert cfg["mode"] == {"type": "verbatim", "timestamp_granularities": ["word"]}
    assert cfg["language_codes"] == ["en"]
    assert "work" not in payload and wav_file.name not in str(payload)
    with wave.open(io.BytesIO(base64.b64decode(payload["input"][0]["data"]))) as clip:
        assert clip.getnframes() == 16000
        with wave.open(str(wav_file)) as original:
            original.setpos(16000)
            assert clip.readframes(16000) == original.readframes(16000)
    marker = next(tmp_path.glob("*gemini-asr*.manifest"))
    receipt = verify_bundle(marker, ["txt", "json", "srt", "vtt"])
    assert receipt["speech_outcome"]["status"] == "recognized"
    assert receipt["model_provenance"]["revision"] is None
    if agent:
        assert json.loads(output)["verified"]
    result = load_transcript(marker.with_suffix(".json"))
    assert result.segments[0].text == "Héllo, world!"
    assert result.segments[0].words[0].start == 1.1
    assert "Héllo, world!" in marker.with_suffix(".srt").read_text()
    assert "00:00:01,100" in marker.with_suffix(".srt").read_text()
    for file in tmp_path.glob("transcript_*"):
        assert KEY not in file.read_bytes()


def test_declined_job_does_not_submit(transport, monkeypatch, wav_file, tmp_path, capsys):
    monkeypatch.setattr("transcriber.providers.gemini.review.review", lambda _: False)
    assert main(["--provider", "gemini", str(wav_file), "-o", str(tmp_path)]) != 0
    assert "GEMINI_APPROVAL_REQUIRED" in capsys.readouterr().err
    transport.request.assert_not_called()
    assert not list(tmp_path.glob("*.manifest"))


def test_silent_clip_does_not_access_key(transport, monkeypatch, wav_file, tmp_path):
    monkeypatch.setattr(vault, "status", lambda *args: pytest.fail("key lookup"))
    assert (
        main(["--provider", "gemini", str(wav_file), "--end-seconds", "0.5", "-o", str(tmp_path)])
        == 0
    )
    receipt = verify_bundle(next(tmp_path.glob("*.manifest")))
    assert receipt["speech_outcome"]["reason"] == "digital_silence"
    transport.request.assert_not_called()


@pytest.mark.parametrize(
    "status,code",
    [
        (302, "GEMINI_REQUEST_FAILED"),
        (403, "GEMINI_ACCESS_DENIED"),
        (429, "GEMINI_QUOTA"),
        (500, "GEMINI_REQUEST_FAILED"),
    ],
)
def test_no_redirect_or_retry(transport, status, code):
    transport.getresponse.return_value.status = status
    with pytest.raises(TranscriptionError) as exc:
        client.send(b"audio", None, KEY)
    assert exc.value.message.code == code
    transport.request.assert_called_once()
    transport.close.assert_called_once()


@pytest.mark.parametrize("value", ["NaNs", "-1s", "2s", "0.3s", None])
def test_invalid_word_times_rejected(value):
    data = response()
    data["steps"][0]["content"][0]["annotations"][1]["end_offset"] = value
    with pytest.raises(TranscriptionError):
        parse_response(data, 0, 1)


@pytest.mark.parametrize(
    "options",
    [
        ["--song"],
        ["--mixed-language"],
        ["--model", "small"],
        ["--youtube-captions"],
        ["--align"],
        ["--profile", "../../work"],
    ],
)
def test_unsupported_options(options):
    with pytest.raises(SystemExit):
        parse_arguments(["--provider", "gemini", "recording.wav", *options])


def test_key_changed_during_review(transport, monkeypatch, wav_file, tmp_path):
    def approve(_):
        vault.native.backend().read.return_value = b"replacement"
        return True

    monkeypatch.setattr("transcriber.providers.gemini.review.review", approve)
    assert main(["--provider", "gemini", str(wav_file), "-o", str(tmp_path)]) != 0
    transport.request.assert_not_called()


def test_missing_key_prevents_review(transport, monkeypatch, wav_file, tmp_path):
    vault.native.backend().exists.return_value = False
    monkeypatch.setattr("transcriber.providers.gemini.review.review", lambda _: pytest.fail())
    assert main(["--provider", "gemini", str(wav_file), "-o", str(tmp_path)]) != 0
    transport.request.assert_not_called()


def test_estimate_and_duration_limit():
    from transcriber.providers.gemini.approval import Plan
    from transcriber.providers.gemini.service import clip_bytes

    assert Plan("work", "audio", 1, 60, 100, None).estimated_usd == 0.0032
    stream = Mock()
    with pytest.raises(TranscriptionError) as error:
        clip_bytes(stream, Mock(seconds=601))
    assert error.value.message.code == "GEMINI_CLIP_LIMIT"
    stream.readframes.assert_not_called()


@pytest.mark.parametrize("entry", ["", "yes", "SEND"])
def test_terminal_requires_explicit_send(entry, monkeypatch, transport, wav_file, tmp_path):
    from transcriber.providers.gemini import approval

    terminal = Mock()
    terminal.stdin.isatty.return_value = True
    terminal.stderr.isatty.return_value = True
    monkeypatch.setattr(approval, "sys", terminal)

    def confirm():
        transport.request.assert_not_called()
        prompt = str(terminal.stderr.write.call_args_list)
        assert "Estimated paid cost" in prompt and "WAV bytes" in prompt
        assert KEY.decode() not in prompt
        return entry

    monkeypatch.setattr("builtins.input", confirm)
    code = main(["--provider", "gemini", str(wav_file), "-o", str(tmp_path)])
    assert (code == 0) == (entry == "SEND")
    assert transport.request.call_count == int(entry == "SEND")
