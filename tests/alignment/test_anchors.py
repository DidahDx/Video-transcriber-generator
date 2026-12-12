import json

import pytest

from transcriber.alignment.anchors import read_anchors
from transcriber.errors import TranscriptionError
from transcriber.transcription.windows import SampleRange


def test_anchor_sections_keep_repeated_lines_in_order(tmp_path):
    path = tmp_path / "anchors.json"
    path.write_text(json.dumps([{"line": 2, "start_seconds": 1}]))
    anchors = read_anchors(path, 3)
    assert list(anchors.sections(SampleRange(0, 48000), ["one", "again", "again"])) == [
        (SampleRange(0, 16000), ["one"]),
        (SampleRange(16000, 48000), ["again", "again"]),
    ]


def test_missing_duration_for_initial_lines_is_rejected(tmp_path):
    path = tmp_path / "anchors.json"
    path.write_text(json.dumps([{"line": 2, "start_seconds": 1}]))
    with pytest.raises(TranscriptionError):
        list(read_anchors(path, 2).sections(SampleRange(16000, 48000), ["one", "two"]))
