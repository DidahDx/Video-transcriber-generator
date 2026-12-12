import html
import json
import math
import re

from transcriber.captions.constants import (
    CAPTION_FORMAT_ERROR,
    MILLISECONDS_PER_SECOND,
    VTT_CUE_SEPARATOR,
)
from transcriber.captions.errors import CaptionUnavailable
from transcriber.transcripts.models import Segment


def caption_segment(start: float, end: float, text: str) -> Segment:
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
        raise CaptionUnavailable(CAPTION_FORMAT_ERROR)
    return Segment(start, end, " ".join(html.unescape(text).split()))


def parse_json3(text: str) -> list[Segment]:
    segments = []
    for event in json.loads(text).get("events", []):
        content = "".join(part.get("utf8", "") for part in event.get("segs", []))
        if not content.strip():
            continue
        start = float(event["tStartMs"]) / MILLISECONDS_PER_SECOND
        end = start + float(event["dDurationMs"]) / MILLISECONDS_PER_SECOND
        segments.append(caption_segment(start, end, content))
    return segments


def vtt_seconds(value: str) -> float:
    result = 0.0
    for part in value.split(":"):
        result = result * 60 + float(part)
    return result


def parse_vtt(text: str) -> list[Segment]:
    segments = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = block.strip().splitlines()
        if not lines or lines[0].startswith(("NOTE", "STYLE", "REGION")):
            continue
        index = next((i for i, line in enumerate(lines) if VTT_CUE_SEPARATOR in line), None)
        if index is None:
            continue
        start, end = lines[index].split(VTT_CUE_SEPARATOR, 1)
        content = re.sub(r"<[^>]*>", "", " ".join(lines[index + 1 :])).strip()
        if content:
            segments.append(
                caption_segment(
                    vtt_seconds(start.strip()), vtt_seconds(end.strip().split()[0]), content
                )
            )
    return segments


def parse_captions(text: str, extension: str) -> list[Segment]:
    try:
        segments = parse_json3(text) if extension == "json3" else parse_vtt(text)
        if not segments:
            raise CaptionUnavailable(CAPTION_FORMAT_ERROR)
        return segments
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        raise CaptionUnavailable(CAPTION_FORMAT_ERROR) from error
