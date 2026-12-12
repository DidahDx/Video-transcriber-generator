from transcriber.transcription.constants import (
    LOW_AVERAGE_LEVEL_DBFS,
    LOW_LEVEL_WARNING,
    NO_SPEECH_WARNING,
    SEGMENT_ENVELOPE_WARNING,
    UNCERTAIN_TIMING_WARNING,
)
from transcriber.transcripts.models import Segment


def quality_warnings(audio: dict, segments: list[Segment]) -> list[str]:
    warnings = list(audio["warnings"])
    if not segments:
        warnings.append(NO_SPEECH_WARNING)
    if any(not s.words or any(w.start == w.end for w in s.words) for s in segments):
        warnings.append(UNCERTAIN_TIMING_WARNING)
    if audio["rms_dbfs"] is not None and audio["rms_dbfs"] < LOW_AVERAGE_LEVEL_DBFS:
        warnings.append(LOW_LEVEL_WARNING)
    if any(
        s.provider_start is not None and (s.start != s.provider_start or s.end != s.provider_end)
        for s in segments
    ):
        warnings.append(SEGMENT_ENVELOPE_WARNING)
    return warnings
