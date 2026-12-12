from collections.abc import Iterator
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

from transcriber.captions.constants import (
    CAPTION_FORMATS,
    CAPTION_TRACK_METHODS,
    DEFAULT_CAPTION_LANGUAGE,
    LIVE_CHAT_TRACK,
)


@dataclass(frozen=True)
class CaptionTrack:
    language: str
    method: str
    formats: list[dict]


def original_formats(formats: list[dict]) -> list[dict]:
    return [
        item
        for extension in CAPTION_FORMATS
        for item in formats
        if item.get("ext") == extension
        and item.get("url")
        and not parse_qs(urlsplit(item["url"]).query).get("tlang")
    ]


def language_order(languages: list[str], requested: str | None, native: str | None) -> list[str]:
    target = (requested or native or DEFAULT_CAPTION_LANGUAGE).replace("_", "-").casefold()
    exact = [key for key in languages if key.casefold() == target]
    base = [key for key in languages if key.split("-")[0].casefold() == target.split("-")[0]]
    other = [] if requested else languages
    return list(dict.fromkeys([*exact, *base, *other]))


def search_tracks(info: dict, requested: str | None) -> Iterator[CaptionTrack]:
    for field, method in CAPTION_TRACK_METHODS:
        tracks = info.get(field) or {}
        languages = [key for key in tracks if key != LIVE_CHAT_TRACK]
        for language in language_order(languages, requested, info.get("language")):
            formats = original_formats(tracks[language])
            if formats:
                yield CaptionTrack(language, method, formats)


def ranked_tracks(info: dict, requested: str | None) -> Iterator[CaptionTrack]:
    preferred = requested or info.get("language") or DEFAULT_CAPTION_LANGUAGE
    preferred_keys = set()
    for track in search_tracks(info, preferred):
        preferred_keys.add((track.method, track.language))
        yield track
    if not requested:
        for track in search_tracks(info, None):
            if (track.method, track.language) not in preferred_keys:
                yield track
