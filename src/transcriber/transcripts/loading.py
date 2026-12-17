import json
import math
from dataclasses import fields
from pathlib import Path

from transcriber.diagnostics.messages import TRANSCRIPT_INVALID, TRANSCRIPT_VERSION_UNSUPPORTED
from transcriber.errors import TranscriptionError
from transcriber.transcripts.constants import SCHEMA_VERSION, TIMESTAMP_ORIGIN, TIMESTAMP_UNIT
from transcriber.transcripts.models import Segment, Transcript, Word
from transcriber.transcripts.provenance import METHOD_LABELS
from transcriber.transcripts.validation import validate_transcript

READABLE_TRANSCRIPT_SCHEMAS = ("1.3", "1.4", "1.5", SCHEMA_VERSION)


def segment_from_dict(data: dict) -> Segment:
    segment_values = {
        field.name: data[field.name] for field in fields(Segment) if field.name in data
    }
    segment_values["words"] = [Word(**word) for word in data.get("words", [])]
    return Segment(**segment_values)


def load_transcript(path: Path) -> Transcript:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["schema_version"] not in READABLE_TRANSCRIPT_SCHEMAS:
            raise TranscriptionError(TRANSCRIPT_VERSION_UNSUPPORTED)
        if (
            data["complete"] is not True
            or data["timestamp_unit"] != TIMESTAMP_UNIT
            or data["timestamp_origin"] != TIMESTAMP_ORIGIN
            or data["generation"]["method"] not in METHOD_LABELS
            or not math.isfinite(data["audio"]["duration_seconds"])
            or data["audio"]["duration_seconds"] < 0
            or not isinstance(data["source"]["provider"], str)
            or not isinstance(data["source"]["id"], str)
        ):
            raise ValueError
        values = {
            field.name: data[field.name] for field in fields(Transcript) if field.name in data
        }
        values["segments"] = [segment_from_dict(segment) for segment in data["segments"]]
        transcript = Transcript(**values)
        validate_transcript(transcript)
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        raise TranscriptionError(TRANSCRIPT_INVALID) from error
    return transcript
