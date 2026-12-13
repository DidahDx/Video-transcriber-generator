import pytest

from tests.reference_audio.scorecard import score


def test_timing_score_reports_unmatched_anchors():
    reference = {
        "text": "one missing two",
        "slice": "test",
        "word_anchors": [
            {"word_index": 0, "start": 0, "end": 0.5},
            {"word_index": 1, "start": 0.5, "end": 1},
            {"word_index": 2, "start": 1, "end": 1.5},
        ],
    }
    transcript = {
        "audio": {"duration_seconds": 2},
        "engine": {},
        "segments": [
            {
                "words": [
                    {"text": "one", "start": 0.1, "end": 0.5},
                    {"text": "two", "start": 1.25, "end": 1.5},
                ]
            }
        ],
        "source": {"sha256": "input"},
        "text": "one two",
    }
    report = score(reference, transcript)
    assert report["word_error_rate"] == pytest.approx(1 / 3)
    assert report["timing"]["matched_anchor_fraction"] == pytest.approx(2 / 3)
    assert report["timing"]["p95_boundary_error_seconds"] == 0.25
