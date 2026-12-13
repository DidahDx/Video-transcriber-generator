import math

from transcriber.feedback.constants import BYTES_PER_GIB, BYTES_PER_KIB, BYTES_PER_MIB
from transcriber.feedback.events import ProgressEvent


def format_bytes(value: float) -> str:
    for scale, label in ((BYTES_PER_GIB, "GiB"), (BYTES_PER_MIB, "MiB"), (BYTES_PER_KIB, "KiB")):
        if value >= scale:
            return f"{value / scale:.1f} {label}"
    return f"{value:.0f} B"


def format_download_amount(event: ProgressEvent) -> str:
    if event.unit != "bytes" or event.completed is None:
        return ""
    if event.transferred_bytes is not None:
        estimate = "~" if event.total_is_estimate else ""
        total = f" / {estimate}{format_bytes(event.total)}" if event.total is not None else ""
        return (
            f"{format_bytes(event.completed)}{total} ready"
            f" | {format_bytes(event.transferred_bytes)} downloaded"
        )
    downloaded = format_bytes(event.completed)
    if event.total is None:
        return f"{downloaded} downloaded"
    estimate = "~" if event.total_is_estimate else ""
    return f"{downloaded} / {estimate}{format_bytes(event.total)}"


def format_download_rate(rate: float | None, unit: str | None) -> str:
    if unit != "bytes" or rate is None or not math.isfinite(rate) or rate < 0:
        return ""
    if rate >= BYTES_PER_MIB:
        return f"{rate / BYTES_PER_MIB:.1f} MiB/s"
    if rate >= BYTES_PER_KIB:
        return f"{rate / BYTES_PER_KIB:.1f} KiB/s"
    return f"{rate:.0f} B/s"


def measured_rate(value: float | None) -> float | None:
    return value if value is not None and math.isfinite(value) and value >= 0 else None
