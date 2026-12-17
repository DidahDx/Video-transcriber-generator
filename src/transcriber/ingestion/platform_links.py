import re
from urllib.parse import parse_qsl, urlencode, urljoin

import urllib3

from transcriber.diagnostics.messages import NETWORK_FAILED, SOURCE_UNSUPPORTED, TIKTOK_SHARE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import (
    MAX_REDIRECTS,
    PLATFORM_PROVIDERS,
    PLATFORM_QUERY_KEYS,
    REDIRECT_STATUSES,
    TIKTOK_HOSTS,
    TIKTOK_SHORT_HOSTS,
    TIKTOK_VIDEO_HOST,
)
from transcriber.ingestion.locations import parse_remote_url
from transcriber.ingestion.network import open_pinned_connection

VIDEO_PATH = re.compile(r"/(?:(?:@[\w.-]+|share)/video|embed)/[0-9]+/?")
SHARE_PATH = re.compile(r"/[A-Za-z0-9_-]+/?")


def clean_platform_link(url: str) -> str:
    parsed = parse_remote_url(url)
    provider = PLATFORM_PROVIDERS.get(parsed.hostname)
    if not provider:
        return url
    allowed = PLATFORM_QUERY_KEYS[provider]
    query = urlencode([(key, value) for key, value in parse_qsl(parsed.query) if key in allowed])
    return parsed._replace(query=query, fragment="").geturl()


def share_destination(url: str, *, failure=TIKTOK_SHARE_FAILED) -> str:
    pool = response = None
    try:
        pool, response = open_pinned_connection(url, False)
        location = response.headers.get("Location")
        if response.status not in REDIRECT_STATUSES or not location:
            raise TranscriptionError(failure)
        return urljoin(url, location)
    except (urllib3.exceptions.HTTPError, TimeoutError) as exc:
        raise TranscriptionError(NETWORK_FAILED) from exc
    finally:
        if response is not None:
            response.close()
        if pool is not None:
            pool.close()


def tiktok_video_link(url: str) -> str:
    """Resolve only TikTok share routes and drop tracking data before each request."""
    for hop in range(MAX_REDIRECTS + 1):
        parsed = parse_remote_url(url)
        if parsed.hostname not in TIKTOK_HOSTS or parsed.port not in (None, 80, 443):
            raise TranscriptionError(TIKTOK_SHARE_FAILED if hop else SOURCE_UNSUPPORTED)
        short = parsed.hostname in TIKTOK_SHORT_HOSTS
        host = parsed.hostname if short else TIKTOK_VIDEO_HOST
        clean = parsed._replace(scheme="https", netloc=host, query="", fragment="").geturl()
        if not short and VIDEO_PATH.fullmatch(parsed.path):
            return clean
        path = parsed.path if short else parsed.path.removeprefix("/t")
        if not (short or parsed.path.startswith("/t/")) or not SHARE_PATH.fullmatch(path):
            raise TranscriptionError(TIKTOK_SHARE_FAILED if hop else SOURCE_UNSUPPORTED)
        if hop == MAX_REDIRECTS:
            break
        url = share_destination(clean)
    raise TranscriptionError(TIKTOK_SHARE_FAILED)
