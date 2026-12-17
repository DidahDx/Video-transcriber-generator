import shutil
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from transcriber.diagnostics.extraction import JAVASCRIPT_UNAVAILABLE
from transcriber.diagnostics.messages import EXTRACTION_FAILED, SIZE_LIMIT
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import (
    DEFAULT_ONLINE_NAME,
    DEFAULT_PLATFORM_CACHE,
    DOWNLOAD_RETRIES,
    JAVASCRIPT_RUNTIMES,
    PLATFORM_AUDIO_FORMAT,
    PLATFORM_OUTPUT_TEMPLATE,
    PLATFORM_PROVIDERS,
    READ_TIMEOUT_SECONDS,
    TIKTOK_EXTRACTOR,
)
from transcriber.ingestion.extraction_errors import extraction_failure
from transcriber.ingestion.extractor_logging import PrivateExtractorLogger
from transcriber.ingestion.locations import parse_remote_url, safe_url
from transcriber.ingestion.models import Source
from transcriber.ingestion.platform_links import clean_platform_link, tiktok_video_link
from transcriber.ingestion.platform_policy import (
    PlatformDownloadGuard,
    twitch_hls_playback_duration,
    validate_platform_info,
)
from transcriber.ingestion.settings import InputLimits
from transcriber.ingestion.social_links import social_video_link
from transcriber.ingestion.social_sites import SOCIAL_SITES


def platform_options(
    workdir: Path,
    guard: PlatformDownloadGuard,
    logger: PrivateExtractorLogger,
) -> dict:
    return {
        "format": PLATFORM_AUDIO_FORMAT,
        "outtmpl": str(workdir / PLATFORM_OUTPUT_TEMPLATE),
        "cachedir": DEFAULT_PLATFORM_CACHE,
        "js_runtimes": {name: {} for name in JAVASCRIPT_RUNTIMES if shutil.which(name)},
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "logger": logger,
        "socket_timeout": READ_TIMEOUT_SECONDS,
        "retries": DOWNLOAD_RETRIES,
        "fragment_retries": DOWNLOAD_RETRIES,
        "max_filesize": guard.limits.max_bytes,
        "match_filter": guard.filter,
        "progress_hooks": [guard.progress],
        "hls_prefer_native": True,
    }


def download_platform(url: str, workdir: Path, limits: InputLimits, progress) -> Source:
    progress.update("inspecting", "Retrieving online audio with yt-dlp…")
    guard = PlatformDownloadGuard(limits, progress)
    logger = PrivateExtractorLogger()
    options = platform_options(workdir, guard, logger)
    provider = PLATFORM_PROVIDERS[parse_remote_url(url).hostname]
    url = clean_platform_link(url)
    if provider in SOCIAL_SITES:
        url = social_video_link(url, provider)
        options["allowed_extractors"] = list(SOCIAL_SITES[provider].extractors)
    elif provider == "tiktok":
        url = tiktok_video_link(url)
        options["allowed_extractors"] = [TIKTOK_EXTRACTOR]
    if provider == "youtube" and not options["js_runtimes"]:
        raise TranscriptionError(JAVASCRIPT_UNAVAILABLE)
    try:
        with YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=True)
            if not info:
                raise TranscriptionError(EXTRACTION_FAILED)
            validate_platform_info(info, limits)
            path = Path(downloader.prepare_filename(info))
    except DownloadError as exc:
        raise TranscriptionError(extraction_failure(exc, logger.hint)) from exc
    if not path.is_file():
        raise TranscriptionError(EXTRACTION_FAILED)
    if path.stat().st_size > limits.max_bytes:
        raise TranscriptionError(SIZE_LIMIT)
    return Source(
        path,
        "platform_url",
        str(info.get("id") or DEFAULT_ONLINE_NAME),
        safe_url(url),
        info.get("title"),
        provider=provider,
        source_id=str(info.get("id") or DEFAULT_ONLINE_NAME),
        hls_playback_duration=twitch_hls_playback_duration(info),
    )
