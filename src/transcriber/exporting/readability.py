import textwrap

from transcriber.exporting.constants import (
    MAX_SUBTITLE_CHARACTERS_PER_SECOND,
    MAX_SUBTITLE_LINES,
    MIN_SUBTITLE_SECONDS,
    SUBTITLE_LINE_WIDTH,
)
from transcriber.exporting.cues import Cue
from transcriber.exporting.timestamps import timestamp


def wrap_cue(text: str) -> list[str]:
    return textwrap.wrap(
        text.replace("-->", "→"),
        SUBTITLE_LINE_WIDTH,
        break_long_words=False,
        break_on_hyphens=False,
    )


def cue_issues(cue: Cue, lines: list[str], rate: float) -> list[str]:
    issues = []
    if rate > MAX_SUBTITLE_CHARACTERS_PER_SECOND:
        issues.append("fast_reading")
    if any(len(line) > SUBTITLE_LINE_WIDTH for line in lines):
        issues.append("line_too_long")
    if len(lines) > MAX_SUBTITLE_LINES:
        issues.append("too_many_lines")
    if cue.end - cue.start < MIN_SUBTITLE_SECONDS:
        issues.append("short_display")
    if timestamp(cue.start) == timestamp(cue.end):
        issues.append("zero_duration_at_milliseconds")
    return issues


def subtitle_quality(cues: list[Cue]) -> dict:
    flagged = []
    for index, cue in enumerate(cues, 1):
        lines = wrap_cue(cue.text)
        rate = sum(map(len, lines)) / (cue.end - cue.start)
        if issues := cue_issues(cue, lines, rate):
            flagged.append(
                {
                    "cue": index,
                    "start": cue.start,
                    "end": cue.end,
                    "characters_per_second": round(rate, 2),
                    "issues": issues,
                }
            )
    return {
        "cue_count": len(cues),
        "flagged_cue_count": len(flagged),
        "thresholds": {
            "max_characters_per_second": MAX_SUBTITLE_CHARACTERS_PER_SECOND,
            "max_line_characters": SUBTITLE_LINE_WIDTH,
            "max_lines": MAX_SUBTITLE_LINES,
            "min_duration_seconds": MIN_SUBTITLE_SECONDS,
        },
        "flagged_cues": flagged,
    }
