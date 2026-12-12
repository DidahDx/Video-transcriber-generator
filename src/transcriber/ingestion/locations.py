from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

from transcriber.diagnostics.messages import SOURCE_UNSUPPORTED, URL_ESCAPED, URL_INVALID
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import HTTP_SCHEMES, LOCAL_FILE_HOSTS


def reject_escaped_http_url(value: str) -> None:
    scheme, delimiter, _ = value.lstrip().partition("://")
    if delimiter and "\\" in value and scheme.rstrip("\\").lower() in HTTP_SCHEMES:
        raise TranscriptionError(URL_ESCAPED)


def parse_remote_url(value: str):
    reject_escaped_http_url(value)
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in HTTP_SCHEMES
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or any(c.isspace() or ord(c) < 32 for c in value)
        ):
            raise ValueError
        _ = parsed.port  # Validate ports before a network client sees them.
        return parsed
    except ValueError as exc:
        raise TranscriptionError(URL_INVALID) from exc


def safe_url(value: str) -> str:
    parsed = parse_remote_url(value)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def local_path(value: str) -> Path | None:
    if value.startswith("file:"):
        parsed = urlsplit(value)
        if parsed.netloc not in LOCAL_FILE_HOSTS or parsed.query or parsed.fragment:
            raise TranscriptionError(SOURCE_UNSUPPORTED)
        return Path(unquote(parsed.path)).expanduser().resolve()
    if urlsplit(value).scheme in HTTP_SCHEMES:
        parse_remote_url(value)
        return None
    if "://" in value:
        reject_escaped_http_url(value)
        raise TranscriptionError(SOURCE_UNSUPPORTED)
    return Path(value).expanduser().resolve()
