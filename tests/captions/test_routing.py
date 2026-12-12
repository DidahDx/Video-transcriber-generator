import json

from transcriber.captions.constants import CAPTION_FETCH_FAILED
from transcriber.captions.errors import CaptionUnavailable
from transcriber.cli.parser import parse_arguments
from transcriber.cli.pipeline import process_source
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


def test_default_prefers_caption_without_loading_audio(monkeypatch, tmp_path, feedback):
    args = parse_arguments([VIDEO_URL, "-o", str(tmp_path)])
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


def test_audio_only_never_probes_youtube_captions(monkeypatch, tmp_path, feedback, transcript):
    args = parse_arguments([VIDEO_URL, "--audio-only", "-o", str(tmp_path)])
    transcript.source.update(provider="youtube", id="test-id")

    def unexpected_caption(*args):
        raise AssertionError("--audio-only must opt out before any caption request")

    monkeypatch.setattr(
        "transcriber.cli.source_selection.youtube_caption_transcript", unexpected_caption
    )
    monkeypatch.setattr(
        "transcriber.cli.pipeline.transcribe_source_audio", lambda *args: transcript
    )
    result = process_source(args, tmp_path, new_run(), feedback)
    assert result.transcript.generation["selection"] == "audio_only"
    assert all("audio-asr" in path.name for path in result.paths)


def test_caption_retrieval_failure_falls_back_to_audio(monkeypatch, tmp_path, feedback, transcript):
    args = parse_arguments([VIDEO_URL, "-o", str(tmp_path)])
    transcript.source.update(provider="youtube", id="test-id")

    def unavailable(*args):
        raise CaptionUnavailable(CAPTION_FETCH_FAILED)

    monkeypatch.setattr("transcriber.cli.source_selection.youtube_caption_transcript", unavailable)
    monkeypatch.setattr(
        "transcriber.cli.pipeline.transcribe_source_audio", lambda *args: transcript
    )
    result = process_source(args, tmp_path, new_run(), feedback)
    assert result.transcript.generation["caption_fallback_reason"] == CAPTION_FETCH_FAILED
    assert result.transcript.generation["method"] == "audio-asr"
