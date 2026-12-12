import json

import pytest

from transcriber.captions.constants import CAPTION_FETCH_FAILED
from transcriber.captions.errors import CaptionUnavailable
from transcriber.cli.parser import parse_arguments
from transcriber.cli.pipeline import process_source
from transcriber.errors import TranscriptionError
from transcriber.exporting.naming import new_run
from transcriber.transcripts.models import Segment, Transcript

VIDEO_URL = "https://www.youtube.com/watch?v=test-id"


def caption_transcript():
    return Transcript(
        {"type": "platform_url", "provider": "youtube", "id": "test-id"},
        {"duration_seconds": 10},
        {"name": "youtube_captions"},
        "en",
        None,
        [Segment(2, 4, "Provider caption")],
        generation={"method": "youtube-auto-captions", "audio_transcribed": False},
    )


def test_requested_captions_do_not_load_audio(monkeypatch, tmp_path, feedback):
    args = parse_arguments([VIDEO_URL, "--youtube-captions", "-o", str(tmp_path)])
    monkeypatch.setattr(
        "transcriber.cli.source_selection.youtube_caption_transcript",
        lambda *args: caption_transcript(),
    )

    def unexpected_audio(*args):
        raise AssertionError("Caption success must not fetch/transcribe audio")

    monkeypatch.setattr("transcriber.cli.pipeline.transcribe_source_audio", unexpected_audio)
    result = process_source(args, tmp_path, new_run(), feedback)
    assert all("youtube-auto-captions" in path.name for path in result.paths)
    data = json.loads(next(p for p in result.paths if p.suffix == ".json").read_text())
    assert data["generation"]["audio_transcribed"] is False
    assert data["segments"][0]["words"] == []
    assert (
        "YouTube automatic captions"
        in next(p for p in result.paths if p.suffix == ".txt").read_text()
    )


@pytest.mark.parametrize(
    ("flags", "selection"), [([], "audio_default"), (["--audio-only"], "audio_only")]
)
def test_audio_mode_never_probes_youtube_captions(
    monkeypatch, tmp_path, feedback, transcript, flags, selection
):
    args = parse_arguments([VIDEO_URL, *flags, "-o", str(tmp_path)])
    transcript.source.update(provider="youtube", id="test-id")

    def unexpected_caption(*args):
        raise AssertionError("Audio mode must not request captions")

    monkeypatch.setattr(
        "transcriber.cli.source_selection.youtube_caption_transcript", unexpected_caption
    )
    monkeypatch.setattr(
        "transcriber.cli.pipeline.transcribe_source_audio", lambda *args: transcript
    )
    result = process_source(args, tmp_path, new_run(), feedback)
    assert result.transcript.generation["selection"] == selection
    assert result.transcript.generation["caption_attempted"] is False
    assert all("audio-asr" in path.name for path in result.paths)


def test_unavailable_captions_do_not_trigger_audio(monkeypatch, tmp_path, feedback):
    args = parse_arguments([VIDEO_URL, "--youtube-captions", "-o", str(tmp_path)])

    def unavailable(*args):
        raise CaptionUnavailable(CAPTION_FETCH_FAILED)

    def unexpected_audio(*args):
        raise AssertionError("Caption mode must not fetch or transcribe audio")

    monkeypatch.setattr("transcriber.cli.source_selection.youtube_caption_transcript", unavailable)
    monkeypatch.setattr("transcriber.cli.pipeline.transcribe_source_audio", unexpected_audio)

    with pytest.raises(TranscriptionError) as error:
        process_source(args, tmp_path, new_run(), feedback)

    assert error.value.message.code == "YOUTUBE_CAPTIONS_UNAVAILABLE"
    assert not list(tmp_path.iterdir())


def test_caption_mode_rejects_other_sources(tmp_path, feedback):
    args = parse_arguments(["local.wav", "--youtube-captions", "-o", str(tmp_path)])

    with pytest.raises(TranscriptionError) as error:
        process_source(args, tmp_path, new_run(), feedback)

    assert error.value.message.code == "YOUTUBE_CAPTIONS_SOURCE"


@pytest.mark.parametrize("conflict", ["--audio-only", "--direct-url"])
def test_caption_mode_cannot_combine_with_audio_flags(conflict):
    with pytest.raises(SystemExit) as error:
        parse_arguments([VIDEO_URL, "--youtube-captions", conflict])

    assert error.value.code == 2
