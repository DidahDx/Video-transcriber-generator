from importlib.metadata import version
from itertools import islice
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from transcriber.captions.constants import (
    CAPTION_FETCH_FAILED,
    CAPTION_FORMAT_ERROR,
    CAPTION_FORMATS,
    CAPTION_MAX_BYTES,
    CAPTION_MAX_TRACK_ATTEMPTS,
    CAPTIONS_UNAVAILABLE,
)
from transcriber.captions.errors import CaptionUnavailable
from transcriber.captions.parsing import parse_captions
from transcriber.captions.selection import ranked_tracks
from transcriber.errors import TranscriptionError
from transcriber.ingestion.direct import download_direct
from transcriber.ingestion.extractor_logging import PrivateExtractorLogger
from transcriber.ingestion.platform import platform_options
from transcriber.ingestion.platform_policy import PlatformDownloadGuard, validate_platform_info
from transcriber.ingestion.settings import InputLimits
from transcriber.transcripts.validation import validate_boundary


def video_caption_metadata(url: str, workdir: Path, limits: InputLimits, feedback) -> dict:
    guard = PlatformDownloadGuard(limits, feedback)
    options = platform_options(workdir, guard, PrivateExtractorLogger())
    options.update(skip_download=True, ignore_no_formats_error=True)
    try:
        with YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=False)
    except DownloadError as error:
        raise CaptionUnavailable(CAPTION_FETCH_FAILED) from error
    if not info:
        raise CaptionUnavailable(CAPTIONS_UNAVAILABLE)
    validate_platform_info(info, limits)
    return info


def retrieve_track(track, workdir, limits, duration, feedback):
    last_error = None
    for item in track.formats[: len(CAPTION_FORMATS)]:
        try:
            payload = download_direct(item["url"], workdir, limits, feedback)
            text = payload.path.read_text(encoding="utf-8-sig")
            segments = parse_captions(text, item["ext"])
            previous_start = 0.0
            for segment in segments:
                validate_boundary(segment.start, segment.end, duration)
                if segment.start < previous_start:
                    raise CaptionUnavailable(CAPTION_FORMAT_ERROR)
                previous_start = segment.start
            return segments, payload.metadata()["sha256"], item["ext"]
        except (TranscriptionError, CaptionUnavailable, UnicodeError) as error:
            last_error = error
    raise CaptionUnavailable(CAPTION_FETCH_FAILED) from last_error


def retrieve_caption_cues(url, workdir, limits, language, feedback):
    feedback.update("captions", "Checking YouTube caption tracks…")
    info = video_caption_metadata(url, workdir, limits, feedback)
    caption_limits = InputLimits(
        min(limits.max_bytes, CAPTION_MAX_BYTES),
        limits.max_duration,
        limits.download_deadline,
    )
    duration = float(info.get("duration") or limits.max_duration)
    last_error = None
    for track in islice(ranked_tracks(info, language), CAPTION_MAX_TRACK_ATTEMPTS):
        try:
            return info, track, *retrieve_track(track, workdir, caption_limits, duration, feedback)
        except CaptionUnavailable as error:
            last_error = error
    reason = CAPTION_FETCH_FAILED if last_error else CAPTIONS_UNAVAILABLE
    raise CaptionUnavailable(reason) from last_error


def caption_engine() -> dict:
    return {
        "name": "youtube_captions",
        "retrieval_tool": "yt-dlp",
        "retrieval_tool_version": version("yt-dlp"),
        "model": None,
        "word_timing_method": None,
        "forced_alignment": False,
        "speaker_diarization": False,
    }
