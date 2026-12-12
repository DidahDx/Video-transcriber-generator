from transcriber.captions.selection import CaptionTrack
from transcriber.captions.service import youtube_caption_transcript
from transcriber.ingestion.settings import InputLimits
from transcriber.transcripts.models import Segment
from transcriber.transcripts.serialization import transcript_to_dict


def test_caption_provenance_never_claims_media_hash_or_acoustic_analysis(
    monkeypatch, tmp_path, feedback
):
    payload = (
        {"id": "test-id", "duration": 10, "title": "Test"},
        CaptionTrack("en", "youtube-auto-captions", []),
        [Segment(2, 4, "Caption text")],
        "caption-checksum",
        "json3",
    )
    monkeypatch.setattr("transcriber.captions.service.retrieve_caption_cues", lambda *args: payload)
    transcript = youtube_caption_transcript(
        "https://www.youtube.com/watch?v=test-id", tmp_path, InputLimits(), "en", feedback
    )
    result = transcript_to_dict(transcript)
    assert result["source"]["sha256"] is None
    assert result["source"]["caption_sha256"] == "caption-checksum"
    assert result["audio"]["analysis_performed"] is False
    assert result["generation"]["audio_transcribed"] is False
    assert result["generation"]["provider_model"] is None
    assert result["language_probability"] is None
    assert result["speech_intervals"] is None
    assert result["caption_intervals"] == [{"start": 2, "end": 4}]
