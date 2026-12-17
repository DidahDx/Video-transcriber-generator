"""Keep unrelated hosted AI credentials out of local transcription processes."""

import os

PROVIDER_KEY_NAMES = frozenset(
    {
        "ANTHROPIC_API_KEY",
        "AZURE_OPENAI_API_KEY",
        "ELEVEN_API_KEY",
        "ELEVENLABS_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GROQ_API_KEY",
        "OPENAI_API_KEY",
        "OPENAI_ADMIN_KEY",
    }
)


def discard_provider_keys() -> None:
    """Call once in a dedicated executable, before starting threads or loading tools."""
    for name in tuple(os.environ):
        if name.upper() in PROVIDER_KEY_NAMES:
            del os.environ[name]


def child_environment() -> dict[str, str]:
    """Filter each launch independently, including calls from an embedded web server."""
    return {k: v for k, v in os.environ.items() if k.upper() not in PROVIDER_KEY_NAMES}
