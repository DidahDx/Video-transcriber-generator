from dataclasses import asdict

from transcriber.transcripts.constants import SCHEMA_VERSION, TIMESTAMP_ORIGIN, TIMESTAMP_UNIT
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.outcome import speech_outcome
from transcriber.transcripts.provenance import (
    METHOD_ALIGNED_TEXT,
    METHOD_AUDIO,
    METHOD_GEMINI,
    METHOD_YOUTUBE,
    METHOD_YOUTUBE_AUTO,
)


def transcript_to_dict(transcript: Transcript) -> dict:
    result = asdict(transcript)
    intervals = [{"start": s.start, "end": s.end} for s in transcript.segments]
    method = transcript.generation["method"]
    lines = transcript.alignment.get("lines") if transcript.alignment else None
    result.update(
        schema_version=SCHEMA_VERSION,
        complete=True,
        speech_outcome=speech_outcome(transcript),
        timestamp_unit=TIMESTAMP_UNIT,
        timestamp_origin=TIMESTAMP_ORIGIN,
        text=(
            "\n".join(line["text"] for line in lines)
            if lines is not None
            else " ".join(s.text.strip() for s in transcript.segments)
        ),
        speech_intervals=intervals if method in (METHOD_AUDIO, METHOD_GEMINI) else None,
        caption_intervals=intervals if method in {METHOD_YOUTUBE, METHOD_YOUTUBE_AUTO} else None,
    )
    if method == METHOD_ALIGNED_TEXT:
        result["aligned_intervals"] = intervals
    return result
