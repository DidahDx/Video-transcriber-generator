from transcriber.diagnostics.extraction import (
    DNS_FAILED,
    DRM_PROTECTED,
    FORMAT_UNAVAILABLE,
    JAVASCRIPT_UNAVAILABLE,
    LOGIN_REQUIRED,
    NETWORK_TIMEOUT,
    TLS_FAILED,
)
from transcriber.diagnostics.messages import ACCESS_DENIED, MEDIA_UNAVAILABLE, RATE_LIMITED

# Upstream messages are inspected internally; only these fixed safe messages are returned.
FAILURE_PATTERNS = (
    (
        DNS_FAILED,
        (
            "failed to resolve",
            "name or service not known",
            "getaddrinfo failed",
            "nodename nor servname",
            "temporary failure in name resolution",
        ),
    ),
    (TLS_FAILED, ("certificate verify failed", "certificate_verify_failed", "ssl certificate")),
    (NETWORK_TIMEOUT, ("timed out", "readtimeout", "connecttimeout")),
    (RATE_LIMITED, ("http error 429", "status code 429", "too many requests")),
    (
        LOGIN_REQUIRED,
        (
            "sign in to confirm",
            "login required",
            "authentication required",
            "private video",
            "members-only",
            "subscriber-only",
        ),
    ),
    (DRM_PROTECTED, ("drm protected", "drm-protected")),
    (
        JAVASCRIPT_UNAVAILABLE,
        (
            "no supported javascript runtime",
            "javascript runtime is required",
            "unsupported javascript runtime",
            "yt-dlp-ejs",
            "js challenge solving failed",
            "signature extraction failed",
            "n challenge solving failed",
        ),
    ),
    (
        MEDIA_UNAVAILABLE,
        (
            "video unavailable",
            "video has been removed",
            "video does not exist",
            "http error 404",
            "http error 410",
        ),
    ),
    (
        ACCESS_DENIED,
        ("http error 401", "http error 403", "status code 403", "not available in your country"),
    ),
    (FORMAT_UNAVAILABLE, ("requested format is not available", "no video formats found")),
)
EXCEPTION_LINK_ATTRIBUTES = ("cause", "reason", "__cause__", "__context__")
MAX_EXCEPTION_LINKS = 20
