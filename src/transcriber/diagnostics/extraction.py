from transcriber.diagnostics.messages import ErrorMessage

DNS_FAILED = ErrorMessage(
    "DNS_FAILED",
    "The video server's hostname could not be resolved.",
    "Check internet/DNS access. In an agent sandbox, allow network access and retry. "
    "Updating the downloader or model will not fix blocked DNS.",
)
NETWORK_TIMEOUT = ErrorMessage(
    "NETWORK_TIMEOUT",
    "The video server did not respond in time.",
    "Check the connection and retry. If the server stays unavailable, use a local copy.",
)
TLS_FAILED = ErrorMessage(
    "TLS_FAILED",
    "A secure connection to the video server could not be established.",
    "Check the system clock and trusted certificates, including any network proxy. "
    "Keep certificate verification enabled.",
)
JAVASCRIPT_UNAVAILABLE = ErrorMessage(
    "JAVASCRIPT_UNAVAILABLE",
    "YouTube's required JavaScript support is unavailable.",
    "Install a supported Node.js or Deno runtime on PATH and run uv sync --locked "
    "to install the project's yt-dlp-ejs dependency.",
)
LOGIN_REQUIRED = ErrorMessage(
    "LOGIN_REQUIRED",
    "The platform reports that this video requires sign-in or additional access.",
    "Check access in your browser. The CLI does not sign in automatically; "
    "provide an authorized local copy instead.",
)
FORMAT_UNAVAILABLE = ErrorMessage(
    "FORMAT_UNAVAILABLE",
    "The platform did not offer a usable audio format for this request.",
    "Check video availability and JavaScript runtime support. "
    "If the problem persists, provide a playable local copy.",
)
DRM_PROTECTED = ErrorMessage(
    "DRM_PROTECTED",
    "The platform reports that this media is DRM-protected.",
    "Choose media available for download or provide an authorized playable local file.",
)
