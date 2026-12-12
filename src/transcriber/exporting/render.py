import json

from transcriber.exporting.constants import (
    JSON_INDENT,
    SRT_TIMESTAMP_SEPARATOR,
    VTT_HEADER,
    VTT_TIMESTAMP_SEPARATOR,
)
from transcriber.exporting.cues import Cue, subtitle_cues
from transcriber.exporting.readability import wrap_cue
from transcriber.exporting.timestamps import timestamp
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import generation_label
from transcriber.transcripts.serialization import transcript_to_dict


def render_cue(cue: Cue, index: int, format_name: str) -> str:
    separator = SRT_TIMESTAMP_SEPARATOR if format_name == "srt" else VTT_TIMESTAMP_SEPARATOR
    timing = f"{timestamp(cue.start, separator)} --> {timestamp(cue.end, separator)}"
    # Both formats are frequently displayed by HTML players.
    wrapped = "\n".join(
        line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        for line in wrap_cue(cue.text)
    )
    return f"{index}\n{timing}\n{wrapped}"


def text_rows(transcript: Transcript) -> list[str]:
    lines = transcript.alignment.get("lines") if transcript.alignment else None
    if lines is None:
        return [
            f"[{timestamp(s.start)} – {timestamp(s.end)}] {s.text}" for s in transcript.segments
        ]
    rows = []
    for line in lines:
        start, end = line["start"], line["end"]
        cue_time = "[untimed]" if start is None else f"[{timestamp(start)} – {timestamp(end)}]"
        rows.append(f"{cue_time} {line['text']}")
    return rows


def render_transcript(
    transcript: Transcript, format_name: str, *, cues: list[Cue] | None = None
) -> str:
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
            + "\n".join(text_rows(transcript))
            + "\n"
        )
    cues = subtitle_cues(transcript) if cues is None else cues
    blocks = [render_cue(cue, index, format_name) for index, cue in enumerate(cues, 1)]
    header = (
        (
            VTT_HEADER + f"NOTE Generated using: {generation_label(transcript.generation)}\n"
            f"Method: {transcript.generation['method']}\n\n"
        )
        if format_name == "vtt"
        else ""
    )
    return header + "\n\n".join(blocks) + "\n"
