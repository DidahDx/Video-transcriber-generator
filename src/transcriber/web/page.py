import json
from html import escape

from transcriber import __version__
from transcriber.feedback.constants import BYTES_PER_GIB
from transcriber.ingestion.constants import PLATFORM_PROVIDERS, PLATFORM_QUERY_KEYS, YOUTUBE_HOSTS
from transcriber.providers.gemini.constants import MAX_SECONDS, MODEL
from transcriber.providers.gemini.options import LOCAL_OPTIONS
from transcriber.providers.vault import DEFAULT_PROFILE, PROFILE, PROVIDERS
from transcriber.transcription.model_capacity import estimated_model_bytes
from transcriber.transcription.model_inventory import available_model_names
from transcriber.web.constants import ASSETS, MAX_UPLOAD_BYTES
from transcriber.web.requests import flag_values

PAGE_SCREENS = {"/": "start", "/saved": "saved", "/guide": "guide"}
PAGE_METADATA = {
    "start": (
        "Transcribe",
        "Transcribe audio or video on this computer and export timestamped transcripts.",
    ),
    "saved": (
        "Verify and re-export",
        "Verify a local export bundle or convert an existing transcript JSON to another format.",
    ),
    "guide": (
        "Guide",
        "Learn how to choose a source, configure local transcription and export subtitles.",
    ),
}


def client_config(token, store) -> dict:
    names = available_model_names()
    return {
        "token": token,
        "active_transcription": store.active_transcription(),
        "version": __version__,
        "providers": PROVIDERS,
        "gemini": {
            "model": MODEL,
            "max_minutes": MAX_SECONDS // 60,
            "local_options": LOCAL_OPTIONS,
        },
        "default_profile": DEFAULT_PROFILE,
        "profile_pattern": PROFILE.pattern,
        "options": flag_values(),
        "private_network": store.allow_private,
        "platform_providers": PLATFORM_PROVIDERS,
        "platform_query_keys": PLATFORM_QUERY_KEYS,
        "youtube_hosts": sorted(YOUTUBE_HOSTS),
        "media_root": str(store.media_root),
        "model_names": names,
        "model_sizes": {name: estimated_model_bytes(name) for name in names},
    }


def render_page(screen: str, config: dict, asset_version: str) -> bytes:
    # Escaping "<" prevents data such as a local path from closing the JSON script element.
    payload = json.dumps(config).replace("<", r"\u003c")
    active_screen = f'<section id="{screen}" class="surface"'
    title, description = PAGE_METADATA[screen]
    nav_route = next(route for route, name in PAGE_SCREENS.items() if name == screen)
    active_nav = f'href="{nav_route}" data-nav'
    page = (ASSETS / "index.html").read_text(encoding="utf-8")
    return (
        page.replace(active_screen + " hidden>", active_screen + ">", 1)
        .replace(active_nav, active_nav + ' aria-current="page"', 1)
        .replace("__PAGE_TITLE__", escape(title), 1)
        .replace("__PAGE_DESCRIPTION__", escape(description), 1)
        .replace("__ASSET_VERSION__", asset_version)
        .replace("__MAX_UPLOAD_LABEL__", f"{MAX_UPLOAD_BYTES / BYTES_PER_GIB:g} GiB")
        .replace("__PAGE_CONFIG__", payload, 1)
        .encode("utf-8")
    )
