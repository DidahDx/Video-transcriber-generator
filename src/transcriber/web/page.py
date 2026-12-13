import json

from transcriber import __version__
from transcriber.feedback.constants import BYTES_PER_GIB
from transcriber.ingestion.constants import YOUTUBE_HOSTS
from transcriber.transcription.model_inventory import SUGGESTED_MODELS
from transcriber.web.constants import ASSETS, MAX_UPLOAD_BYTES
from transcriber.web.requests import flag_values

PAGE_SCREENS = {"/": "start", "/saved": "saved", "/guide": "guide"}


def client_config(token, store) -> dict:
    return {
        "token": token,
        "version": __version__,
        "options": flag_values(),
        "private_network": store.allow_private,
        "youtube_hosts": sorted(YOUTUBE_HOSTS),
        "media_root": str(store.media_root),
        "model_names": SUGGESTED_MODELS,
    }


def render_page(screen: str, config: dict) -> bytes:
    # Escaping "<" prevents data such as a local path from closing the JSON script element.
    payload = json.dumps(config).replace("<", r"\u003c")
    active_screen = f'<section id="{screen}" class="surface"'
    page = (ASSETS / "index.html").read_text(encoding="utf-8")
    return (
        page.replace(active_screen + " hidden>", active_screen + ">", 1)
        .replace("__MAX_UPLOAD_LABEL__", f"{MAX_UPLOAD_BYTES / BYTES_PER_GIB:g} GiB")
        .replace("__PAGE_CONFIG__", payload, 1)
        .encode("utf-8")
    )
