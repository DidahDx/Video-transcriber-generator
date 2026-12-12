import json
import re
import unicodedata
from dataclasses import dataclass

from tests.reference_audio.constants import (
    ANNOTATION_PATTERN,
    CASE_MANIFEST,
    REFERENCE_DIRECTORY,
    REFERENCE_LINE_PATTERN,
)


@dataclass(frozen=True)
class ReferenceLine:
    start: int
    text: str


def load_cases() -> list[dict]:
    try:
        return json.loads(CASE_MANIFEST.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def normalized_tokens(text: str) -> list[str]:
    text = re.sub(ANNOTATION_PATTERN, " ", text)
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def parse_reference(text: str) -> list[ReferenceLine]:
    result = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        match = re.fullmatch(REFERENCE_LINE_PATTERN, raw.strip().removesuffix("\\"))
        if match is None:
            raise ValueError(f"Reference line has no readable timestamp: {raw!r}")
        start = 0
        for part in match[1].split(":"):
            start = start * 60 + int(part)
        if result and start < result[-1].start:
            raise ValueError("Reference timestamps must not move backwards.")
        result.append(ReferenceLine(start, match[2]))
    return result


def reference_lines(case: dict) -> list[ReferenceLine]:
    return parse_reference(
        (REFERENCE_DIRECTORY / case["reference_file"]).read_text(encoding="utf-8")
    )
