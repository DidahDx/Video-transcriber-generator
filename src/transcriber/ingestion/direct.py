import time
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import urllib3

from transcriber.diagnostics.messages import (
    ACCESS_DENIED,
    MEDIA_UNAVAILABLE,
    NETWORK_FAILED,
    RATE_LIMITED,
    REDIRECT_FAILED,
    SIZE_LIMIT,
    URL_NOT_MEDIA,
)
from transcriber.errors import TranscriptionError
from transcriber.feedback.constants import DOWNLOAD_COMPLETE_STAGE
from transcriber.ingestion.constants import (
    DEFAULT_ONLINE_NAME,
    DIRECT_DOWNLOAD_FILENAME,
    DOWNLOAD_BLOCK_BYTES,
    HTTP_ACCESS_DENIED,
    HTTP_NOT_FOUND,
    HTTP_RATE_LIMITED,
    HTTP_SUCCESS_MAX,
    HTTP_SUCCESS_MIN,
    MAX_REDIRECTS,
    REDIRECT_STATUSES,
)
from transcriber.ingestion.locations import safe_url
from transcriber.ingestion.models import Source
from transcriber.ingestion.network import open_pinned_connection
from transcriber.ingestion.platform_links import clean_platform_link
from transcriber.ingestion.settings import InputLimits


def validate_response(response, max_bytes: int) -> None:
    if response.status in HTTP_ACCESS_DENIED:
        raise TranscriptionError(ACCESS_DENIED)
    if response.status in HTTP_NOT_FOUND:
        raise TranscriptionError(MEDIA_UNAVAILABLE)
    if response.status == HTTP_RATE_LIMITED:
        raise TranscriptionError(RATE_LIMITED)
    if not HTTP_SUCCESS_MIN <= response.status <= HTTP_SUCCESS_MAX:
        raise TranscriptionError(NETWORK_FAILED)
    if "text/html" in response.headers.get("Content-Type", "").lower():
        raise TranscriptionError(URL_NOT_MEDIA)
    length = response.headers.get("Content-Length", "")
    if length.isdigit() and int(length) > max_bytes:
        raise TranscriptionError(SIZE_LIMIT)


def save_response(response, target: Path, limits: InputLimits, deadline: float, progress) -> None:
    received = 0
    transfer_started = time.monotonic()
    length = response.headers.get("Content-Length", "")
    total = int(length) if length.isdigit() else None
    with target.open("wb") as handle:
        for block in response.stream(DOWNLOAD_BLOCK_BYTES, decode_content=False):
            if time.monotonic() > deadline:
                raise TranscriptionError(NETWORK_FAILED)
            received += len(block)
            if received > limits.max_bytes:
                raise TranscriptionError(SIZE_LIMIT)
            handle.write(block)
            elapsed = time.monotonic() - transfer_started
            progress.update(
                "downloading",
                "Downloading media…",
                received,
                total,
                "bytes",
                received / elapsed if elapsed > 0 else None,
            )
    elapsed = time.monotonic() - transfer_started
    progress.update(
        DOWNLOAD_COMPLETE_STAGE,
        "Downloaded media",
        received,
        received,
        "bytes",
        received / elapsed if elapsed > 0 else None,
    )


def download_direct(
    url: str, workdir: Path, limits: InputLimits, progress, *, clean_links=False
) -> Source:
    """Clean user-submitted links only. Provider-issued caption URLs require signatures."""
    progress.update("downloading", "Downloading media…")
    target = workdir / DIRECT_DOWNLOAD_FILENAME
    current = url
    deadline = time.monotonic() + limits.download_deadline
    for _ in range(MAX_REDIRECTS + 1):
        pool, response = None, None
        try:
            if clean_links:
                current = clean_platform_link(current)
            pool, response = open_pinned_connection(current, limits.allow_private_network)
            if response.status in REDIRECT_STATUSES:
                location = response.headers.get("Location")
                if not location or time.monotonic() > deadline:
                    raise TranscriptionError(REDIRECT_FAILED)
                current = urljoin(current, location)
                continue
            validate_response(response, limits.max_bytes)
            save_response(response, target, limits, deadline, progress)
            name = Path(unquote(urlsplit(url).path)).stem or DEFAULT_ONLINE_NAME
            return Source(target, "direct_url", name, safe_url(url), provider="url", source_id=name)
        except (urllib3.exceptions.HTTPError, TimeoutError) as exc:
            raise TranscriptionError(NETWORK_FAILED) from exc
        finally:
            if response:
                response.close()
            if pool:
                pool.close()
    raise TranscriptionError(REDIRECT_FAILED)
