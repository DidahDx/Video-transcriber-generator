from transcriber.diagnostics.messages import ErrorMessage

MODEL = "gemini-transcribe-1"
PROVIDER = "gemini"
HOST = "generativelanguage.googleapis.com"
PATH = "/v1beta/interactions"
# Google model card, 2026-12-17, estimated combined audio and text cost.
ESTIMATED_USD_PER_MINUTE = 0.0032
MAX_SECONDS = 600
TIMEOUT_SECONDS = 180
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_WORDS = 30000

TOO_LONG = ErrorMessage(
    "GEMINI_CLIP_LIMIT",
    f"Gemini accepts up to {MAX_SECONDS // 60} minutes in this app.",
    "Select a shorter clip or use local transcription.",
)
BAD_RESPONSE = ErrorMessage(
    "GEMINI_RESPONSE_INVALID",
    "Gemini did not return a complete, timed transcript.",
    "Check provider usage before retrying or use local recognition.",
)
REQUEST_FAILED = ErrorMessage(
    "GEMINI_REQUEST_FAILED",
    "The Gemini request did not complete successfully.",
    "The request may have reached Google. Check usage before trying again.",
)
AUTH_FAILED = ErrorMessage(
    "GEMINI_ACCESS_DENIED",
    "Google denied this request.",
    "Check the project's API access and saved key. Do not share it.",
)
QUOTA = ErrorMessage(
    "GEMINI_QUOTA",
    "Gemini rejected the request due to a quota or rate limit.",
    "Check your project limits or switch to local recognition.",
)
APPROVAL_REQUIRED = ErrorMessage(
    "GEMINI_APPROVAL_REQUIRED",
    "No audio was sent. Gemini requires explicit approval.",
    "Use a private interactive terminal or the website to approve this specific upload.",
)
