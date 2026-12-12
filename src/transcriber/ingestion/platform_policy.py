from math import isfinite

from transcriber.diagnostics.messages import (
    DURATION_LIMIT,
    LIVE_UNSUPPORTED,
    PLAYLIST_UNSUPPORTED,
    SIZE_LIMIT,
)
from transcriber.errors import TranscriptionError
from transcriber.feedback.constants import DOWNLOAD_COMPLETE_STAGE
from transcriber.ingestion.constants import (
    HLS_DOWNLOAD_PROTOCOLS,
    PLAYLIST_TYPES,
    TWITCH_VOD_EXTRACTOR,
    UNFINISHED_LIVE_STATES,
)
from transcriber.ingestion.settings import InputLimits


def validate_platform_info(info: dict, limits: InputLimits) -> None:
    if info.get("is_live") or info.get("live_status") in UNFINISHED_LIVE_STATES:
        raise TranscriptionError(LIVE_UNSUPPORTED)
    if info.get("_type") in PLAYLIST_TYPES:
        raise TranscriptionError(PLAYLIST_UNSUPPORTED)
    if info.get("duration") and info["duration"] > limits.max_duration:
        raise TranscriptionError(DURATION_LIMIT)
    if info.get("filesize") and info["filesize"] > limits.max_bytes:
        raise TranscriptionError(SIZE_LIMIT)


def twitch_hls_playback_duration(info: dict) -> float | None:
    duration = info.get("duration")
    if (
        info.get("extractor_key") == TWITCH_VOD_EXTRACTOR
        and info.get("protocol") in HLS_DOWNLOAD_PROTOCOLS
        and isinstance(duration, int | float)
        and isfinite(duration)
        and duration > 0
    ):
        return float(duration)
    return None


class PlatformDownloadGuard:
    def __init__(self, limits: InputLimits, feedback):
        self.limits = limits
        self.feedback = feedback
        self.last_speed = None

    def filter(self, info: dict, *, incomplete: bool = False):
        validate_platform_info(info, self.limits)
        return None

    def progress(self, event: dict) -> None:
        if event.get("downloaded_bytes", 0) > self.limits.max_bytes:
            raise TranscriptionError(SIZE_LIMIT)
        if event.get("speed") is not None:
            self.last_speed = event["speed"]
        finished = event.get("status") == "finished"
        message = "Downloaded platform audio" if finished else "Downloading platform audio…"
        total = event.get("total_bytes") or event.get("total_bytes_estimate")
        estimated = not event.get("total_bytes") and bool(event.get("total_bytes_estimate"))
        if finished and event.get("downloaded_bytes") is not None:
            total, estimated = event["downloaded_bytes"], False
        self.feedback.update(
            DOWNLOAD_COMPLETE_STAGE if finished else "downloading",
            message,
            event.get("downloaded_bytes"),
            total,
            "bytes",
            self.last_speed,
            total_is_estimate=estimated,
        )
