"""The public interface returns local presence only, never a credential."""

import re
from hmac import compare_digest

from transcriber.diagnostics.messages import EXIT_USAGE, ErrorMessage
from transcriber.errors import TranscriptionError
from transcriber.providers import native

PROVIDERS = {"gemini": "Gemini", "groq": "Groq", "openai": "OpenAI", "elevenlabs": "ElevenLabs"}
DEFAULT_PROFILE = "default"
PROFILE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
PREFIX = "video-transcriber-generator.provider.v1"
# Windows allows 2560 bytes for a credential stored as UTF-16.
MAX_BYTES = 1280
UNAVAILABLE = ErrorMessage(
    "VAULT_UNAVAILABLE",
    "The system credential store could not complete this operation.",
    "Unlock your OS credential store and check the saved status before retrying.",
)
INVALID = ErrorMessage(
    "PROFILE_INVALID",
    "Choose a supported provider and profile.",
    "Use 1–32 lowercase letters, digits, hyphens or underscores. Start with a letter or digit.",
    EXIT_USAGE,
)
MISSING = ErrorMessage(
    "KEY_MISSING", "There is no saved key for this profile.", "Use providers connect first."
)
EXISTS = ErrorMessage(
    "KEY_EXISTS", "This profile already has a saved key.", "Use providers replace to change it."
)
BAD_KEY = ErrorMessage(
    "KEY_INVALID",
    "The key is empty or has unsupported characters.",
    f"Paste a single printable ASCII key of up to {MAX_BYTES} characters without spaces.",
    EXIT_USAGE,
)


def _service(provider, profile):
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise TranscriptionError(INVALID)
    if not isinstance(profile, str) or not PROFILE.fullmatch(profile):
        raise TranscriptionError(INVALID)
    return f"{PREFIX}.{provider}.{profile}"


def _call(method, *args):
    try:
        return getattr(native.backend(), method)(*args)
    except Exception:
        # Backend exceptions may include credentials. Drop even the exception context.
        pass
    raise TranscriptionError(UNAVAILABLE)


def status(provider, profile=DEFAULT_PROFILE):
    return {"provider": provider, "saved": _call("exists", _service(provider, profile))}


def save(provider, profile, key, *, replace=False):
    service = _service(provider, profile)
    if not key or len(key) > MAX_BYTES or not all("!" <= c <= "~" for c in key):
        raise TranscriptionError(BAD_KEY)
    if _call("exists", service) != replace:
        raise TranscriptionError(MISSING if replace else EXISTS)
    value = key.encode("ascii")
    _call("write", service, value, replace)
    stored = _call("read", service)
    if not isinstance(stored, bytes) or not compare_digest(value, stored):
        raise TranscriptionError(UNAVAILABLE)


def request_key(provider, profile):
    """For the authenticated transport only. Never include this in status or job data."""
    value = _call("read", _service(provider, profile))
    if not isinstance(value, bytes) or not value or not all(33 <= c <= 126 for c in value):
        raise TranscriptionError(UNAVAILABLE)
    return value


def remove(provider, profile):
    service = _service(provider, profile)
    if not _call("exists", service):
        raise TranscriptionError(MISSING)
    _call("remove", service)
    if _call("exists", service):
        raise TranscriptionError(UNAVAILABLE)
