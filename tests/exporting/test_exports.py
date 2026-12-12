import json

import pytest

from transcriber.errors import TranscriptionError
from transcriber.exporting.cues import subtitle_cues
from transcriber.exporting.timestamps import timestamp
from transcriber.exporting.writer import export_transcript
from transcriber.transcripts.models import Segment, Word
from transcriber.transcripts.validation import validate_transcript


def test_exports_keep_original_timeline_and_word_data(transcript, tmp_path):
    paths = export_transcript(transcript, tmp_path, "test", ["txt", "json", "srt", "vtt"], False)
    assert len(paths) == 4
    assert "01:00:01,000 --> 01:00:02,000" in (tmp_path / "test.srt").read_text()
    assert (tmp_path / "test.vtt").read_text().startswith("WEBVTT\n\n")
    result = json.loads((tmp_path / "test.json").read_text())
    assert result["segments"][1]["words"][0]["start"] == 3601
    assert result["complete"] is True
    assert timestamp(3599.9999) == "01:00:00.000"


def test_existing_outputs_and_symlinks_are_protected(transcript, tmp_path):
    target = tmp_path / "test.txt"
    target.write_text("original")
    with pytest.raises(TranscriptionError):
        export_transcript(transcript, tmp_path, "test", ["txt"], False)
    assert target.read_text() == "original"
    target.unlink()
    original = tmp_path / "original.txt"
    original.write_text("keep")
    target.symlink_to(original)
    with pytest.raises(TranscriptionError):
        export_transcript(transcript, tmp_path, "test", ["txt"], True)
    assert original.read_text() == "keep"


def test_zero_duration_word_is_retained_in_segment_cue(transcript):
    transcript.segments = [Segment(1, 2, "Keep this.", [Word("Keep", 1, 1), Word(" this.", 1, 2)])]
    assert subtitle_cues(transcript)[0].text == "Keep this."


def test_bad_engine_timing_is_not_exported(transcript, tmp_path):
    transcript.segments[0].start = float("nan")
    with pytest.raises(TranscriptionError):
        export_transcript(transcript, tmp_path, "test", ["json"], False)
    assert not list(tmp_path.iterdir())


def test_silence_splits_cues_without_losing_text(transcript):
    transcript.segments = [
        Segment(
            1,
            20,
            "Before. After.",
            [
                Word(" Before.", 1, 2),
                Word(" After.", 19, 20),
            ],
        )
    ]
    cues = subtitle_cues(transcript)
    assert [(c.start, c.end) for c in cues] == [(1, 2), (19, 20)]
    assert " ".join(c.text for c in cues) == "Before. After."


def test_out_of_order_words_fail_validation(transcript):
    transcript.segments[0].words.reverse()
    with pytest.raises(TranscriptionError):
        validate_transcript(transcript)
