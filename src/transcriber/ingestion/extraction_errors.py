import socket
import ssl

from transcriber.diagnostics.extraction import (
    DNS_FAILED,
    FORMAT_UNAVAILABLE,
    NETWORK_TIMEOUT,
    TLS_FAILED,
)
from transcriber.diagnostics.messages import (
    ACCESS_DENIED,
    EXTRACTION_FAILED,
    MEDIA_UNAVAILABLE,
    RATE_LIMITED,
    ErrorMessage,
)
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import HTTP_ACCESS_DENIED, HTTP_NOT_FOUND, HTTP_RATE_LIMITED
from transcriber.ingestion.extraction_patterns import (
    EXCEPTION_LINK_ATTRIBUTES,
    FAILURE_PATTERNS,
    MAX_EXCEPTION_LINKS,
)


def classify_message(message: str) -> ErrorMessage | None:
    normalized = message.casefold()
    for result, markers in FAILURE_PATTERNS:
        if any(marker in normalized for marker in markers):
            return result
    return None


def exception_chain(error: BaseException) -> list[BaseException]:
    pending, seen, result = [error], set(), []
    while pending and len(result) < MAX_EXCEPTION_LINKS:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        result.append(current)
        for attribute in EXCEPTION_LINK_ATTRIBUTES:
            linked = getattr(current, attribute, None)
            if isinstance(linked, BaseException):
                pending.append(linked)
        info = getattr(current, "exc_info", None)
        if isinstance(info, tuple) and len(info) > 1 and isinstance(info[1], BaseException):
            pending.append(info[1])
    return result


def classify_exception(error: BaseException) -> ErrorMessage | None:
    if isinstance(error, TranscriptionError):
        return error.message
    if isinstance(error, socket.gaierror):
        return DNS_FAILED
    if isinstance(error, ssl.SSLError):
        return TLS_FAILED
    if isinstance(error, TimeoutError):
        return NETWORK_TIMEOUT
    status = getattr(error, "status", None)
    if not isinstance(status, int):
        return None
    if status in HTTP_ACCESS_DENIED:
        return ACCESS_DENIED
    if status in HTTP_NOT_FOUND:
        return MEDIA_UNAVAILABLE
    if status == HTTP_RATE_LIMITED:
        return RATE_LIMITED
    return None


def extraction_failure(error: BaseException, hint: ErrorMessage | None = None) -> ErrorMessage:
    chain = exception_chain(error)
    for candidate in chain:
        if result := classify_exception(candidate):
            return result
    for candidate in chain:
        if result := classify_message(str(candidate)):
            return (hint or result) if result == FORMAT_UNAVAILABLE else result
    return hint or EXTRACTION_FAILED
