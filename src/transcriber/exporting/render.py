import json
import textwrap

from transcriber.exporting.constants import (
    JSON_INDENT,
    SRT_TIMESTAMP_SEPARATOR,
    SUBTITLE_LINE_WIDTH,
    VTT_HEADER,
    VTT_TIMESTAMP_SEPARATOR,
)
from transcriber.exporting.cues import Cue, subtitle_cues
from transcriber.exporting.timestamps import timestamp
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import generation_label
from transcriber.transcripts.serialization import transcript_to_dict


def render_cue(cue: Cue, index: int, format_name: str) -> str:
    separator = SRT_TIMESTAMP_SEPARATOR if format_name == "srt" else VTT_TIMESTAMP_SEPARATOR
    timing = f"{timestamp(cue.start, separator)} --> {timestamp(cue.end, separator)}"
    text = cue.text.replace("-->", "→")
    # Both formats are frequently displayed by HTML players.
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    wrapped = "\n".join(textwrap.wrap(text, SUBTITLE_LINE_WIDTH, break_long_words=False))
    return f"{index}\n{timing}\n{wrapped}"


def render_transcript(transcript: Transcript, format_name: str) -> str:
    if format_name == "json":
        return (
            json.dumps(
                transcript_to_dict(transcript),
                ensure_ascii=False,
                indent=JSON_INDENT,
                allow_nan=False,
            )
            + "\n"
        )
    if format_name == "txt":
        return (
            f"# Generated using: {generation_label(transcript.generation)}\n"
            f"# Method: {transcript.generation['method']}\n\n"
            + "\n".join(
                f"[{timestamp(s.start)} – {timestamp(s.end)}] {s.text}" for s in transcript.segments
            )
            + "\n"
        )
    blocks = [
        render_cue(cue, index, format_name)
        for index, cue in enumerate(subtitle_cues(transcript), 1)
    ]
    header = (
        (
            VTT_HEADER + f"NOTE Generated using: {generation_label(transcript.generation)}\n"
            f"Method: {transcript.generation['method']}\n\n"
        )
        if format_name == "vtt"
        else ""
    )
    return header + "\n\n".join(blocks) + "\n"
