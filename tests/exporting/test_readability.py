import json

from transcriber.exporting.writer import export_transcript
from transcriber.transcripts.models import Segment, Transcript


def test_flags_readability_without_changing_cue_times(tmp_path):
    transcript = Transcript(
        {},
        {"duration_seconds": 2},
        {},
        "en",
        None,
        [Segment(1.0, 1.2, "A" * 43 + " " + "several separate words " * 5)],
    )
    paths = export_transcript(transcript, tmp_path, "fast", ["json", "srt", "vtt"], False)
    data = json.loads(paths[0].read_text())
    (flagged,) = data["subtitle_quality"]["flagged_cues"]
    assert flagged["cue"] == 1
    assert set(flagged["issues"]) == {
        "fast_reading",
        "line_too_long",
        "too_many_lines",
        "short_display",
    }
    assert (flagged["start"], flagged["end"]) == (1.0, 1.2)
    assert "00:00:01,000 --> 00:00:01,200" in paths[1].read_text()
    assert "00:00:01.000 --> 00:00:01.200" in paths[2].read_text()


def test_wrap_happens_before_escaping_markup(tmp_path):
    text = "& " * 16
    transcript = Transcript({}, {"duration_seconds": 3}, {}, "en", None, [Segment(1, 3, text)])
    (srt,) = export_transcript(transcript, tmp_path, "symbols", ["srt"], False)
    assert srt.read_text().splitlines()[-1].count("&amp;") == 16
    assert transcript.subtitle_quality["flagged_cue_count"] == 0
