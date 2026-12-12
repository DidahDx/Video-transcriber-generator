import socket
import ssl

import pytest
from yt_dlp.utils import DownloadError, ExtractorError

from transcriber.diagnostics.extraction import JAVASCRIPT_UNAVAILABLE
from transcriber.diagnostics.messages import DURATION_LIMIT
from transcriber.errors import TranscriptionError
from transcriber.ingestion.extraction_errors import extraction_failure
from transcriber.ingestion.extractor_logging import PrivateExtractorLogger


@pytest.mark.parametrize(
    "error,code",
    [
        (socket.gaierror("network blocked"), "DNS_FAILED"),
        (TimeoutError("untrusted detail"), "NETWORK_TIMEOUT"),
        (ssl.SSLError("untrusted detail"), "TLS_FAILED"),
        (TranscriptionError(DURATION_LIMIT), "DURATION_LIMIT"),
    ],
)
def test_typed_nested_causes_are_preserved(error, code):
    wrapped = ExtractorError("Retrieval failed", cause=error)
    failure = DownloadError("Unable to download", exc_info=(type(wrapped), wrapped, None))
    assert extraction_failure(failure).code == code


@pytest.mark.parametrize(
    "reported,code",
    [
        ("Failed to resolve www.youtube.com", "DNS_FAILED"),
        ("HTTP Error 403: Forbidden", "ACCESS_DENIED"),
        ("HTTP Error 429: Too Many Requests", "RATE_LIMITED"),
        ("Video has been removed", "MEDIA_UNAVAILABLE"),
        ("Sign in to confirm you're not a bot", "LOGIN_REQUIRED"),
        ("Private video", "LOGIN_REQUIRED"),
        ("No supported JavaScript runtime could be found", "JAVASCRIPT_UNAVAILABLE"),
        ("Requested format is not available", "FORMAT_UNAVAILABLE"),
        ("DRM-protected media", "DRM_PROTECTED"),
        ("Unexpected decoder request", "EXTRACTION_FAILED"),
    ],
)
def test_upstream_reports_map_to_fixed_safe_messages(reported, code):
    error = DownloadError(f"{reported}: https://user:secret@example.com/?token=private")
    result = extraction_failure(error)
    assert result.code == code
    assert "secret" not in result.summary + result.action
    assert "token=private" not in result.summary + result.action


def test_runtime_warning_is_more_helpful_than_later_missing_format():
    logger = PrivateExtractorLogger()
    logger.warning("No supported JavaScript runtime could be found: https://example.com/?secret=1")
    result = extraction_failure(DownloadError("Requested format is not available"), logger.hint)
    assert result == JAVASCRIPT_UNAVAILABLE
    assert vars(logger) == {"hint": JAVASCRIPT_UNAVAILABLE}


def test_network_failure_takes_precedence_over_runtime_warning():
    result = extraction_failure(DownloadError("Failed to resolve server"), JAVASCRIPT_UNAVAILABLE)
    assert result.code == "DNS_FAILED"


def test_cyclic_exception_links_terminate():
    error = DownloadError("unknown error")
    error.__cause__ = error
    assert extraction_failure(error).code == "EXTRACTION_FAILED"
