import io
import json

from transcriber.feedback.reporter import ProgressReporter


def test_redirected_auto_progress_has_no_ansi():
    output = io.StringIO()
    with ProgressReporter("auto", output) as reporter:
        reporter.update("transcribing", "Transcribing audio…", 5, 10, "audio_seconds")
    assert "50%" in output.getvalue()
    assert "\x1b" not in output.getvalue()


def test_json_progress_preserves_stage_units_and_unknown_total():
    output = io.StringIO()
    with ProgressReporter("json", output) as reporter:
        reporter.update("loading", "Loading model…")
        reporter.update("transcribing", "Transcribing audio…", 25, 100, "audio_seconds")
    events = [json.loads(line) for line in output.getvalue().splitlines()]
    assert events[0]["total"] is None
    assert events[-1]["completed"] == 25
    assert events[-1]["unit"] == "audio_seconds"


def test_quiet_progress_emits_nothing():
    output = io.StringIO()
    with ProgressReporter("none", output) as reporter:
        reporter.update("downloading", "Downloading media…", 1, 10, "bytes")
    assert output.getvalue() == ""
