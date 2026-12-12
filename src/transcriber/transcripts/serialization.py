from dataclasses import asdict

from transcriber.transcripts.constants import SCHEMA_VERSION, TIMESTAMP_ORIGIN, TIMESTAMP_UNIT
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import METHOD_AUDIO


def transcript_to_dict(transcript: Transcript) -> dict:
    result = asdict(transcript)
    intervals = [{"start": s.start, "end": s.end} for s in transcript.segments]
    audio_asr = transcript.generation["method"] == METHOD_AUDIO
    result.update(
        schema_version=SCHEMA_VERSION,
        complete=True,
        timestamp_unit=TIMESTAMP_UNIT,
        timestamp_origin=TIMESTAMP_ORIGIN,
        text=" ".join(s.text.strip() for s in transcript.segments),
        speech_intervals=intervals if audio_asr else None,
        caption_intervals=intervals if not audio_asr else None,
    )
    return result
