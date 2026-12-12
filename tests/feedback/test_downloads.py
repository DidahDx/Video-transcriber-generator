import io
import json

import pytest

from transcriber.feedback.events import ProgressEvent
from transcriber.feedback.rates import format_bytes, format_download_amount, format_download_rate
from transcriber.feedback.reporter import ProgressReporter
from transcriber.ingestion.platform_policy import PlatformDownloadGuard
from transcriber.ingestion.settings import InputLimits


@pytest.mark.parametrize(
    "value,label",
    [(512, "512 B"), (2048, "2.0 KiB"), (3 * 1024**2, "3.0 MiB"), (1024**3, "1.0 GiB")],
)
def test_download_byte_units(value, label):
    assert format_bytes(value) == label


def test_homebrew_style_plain_feedback_contains_amount_total_and_speed():
    output = io.StringIO()
    with ProgressReporter("plain", output) as reporter:
        reporter.update(
            "downloading", "Downloading media…", 1024**2, 2 * 1024**2, "bytes", 512 * 1024
        )
    text = output.getvalue()
    assert "50%" in text
    assert "1.0 MiB / 2.0 MiB" in text
    assert "512.0 KiB/s" in text


def test_unknown_and_estimated_totals_are_honest():
    unknown = ProgressEvent("downloading", "Downloading", 1024, unit="bytes")
    estimate = ProgressEvent(
        "downloading", "Downloading", 1024, 2048, "bytes", total_is_estimate=True
    )
    assert format_download_amount(unknown) == "1.0 KiB downloaded"
    assert format_download_amount(estimate) == "1.0 KiB / ~2.0 KiB"
    assert format_download_rate(None, "bytes") == ""
    assert format_download_rate(1024, "audio_seconds") == ""


def test_finished_platform_download_emits_full_size_even_when_fast():
    output = io.StringIO()
    with ProgressReporter("json", output) as reporter:
        guard = PlatformDownloadGuard(InputLimits(), reporter)
        guard.progress(
            {
                "status": "downloading",
                "downloaded_bytes": 1024,
                "total_bytes_estimate": 2048,
                "speed": 4096,
            }
        )
        guard.progress({"status": "finished", "downloaded_bytes": 2048, "total_bytes": 2048})
    events = [json.loads(line) for line in output.getvalue().splitlines()]
    assert events[0]["total_is_estimate"] is True
    assert events[-1]["stage"] == "downloaded"
    assert events[-1]["completed"] == events[-1]["total"] == 2048
    assert events[-1]["total_is_estimate"] is False
    assert events[-1]["rate_per_second"] == 4096
