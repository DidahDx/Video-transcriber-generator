from transcriber.audio.statistics import analysis_signal
from transcriber.transcription.constants import (
    LOW_AVERAGE_LEVEL_DBFS,
    LOW_LEVEL_WARNING,
    NO_SPEECH_WARNING,
    SEGMENT_ENVELOPE_WARNING,
    UNCERTAIN_TIMING_WARNING,
    VAD_REMOVED_ALL_WARNING,
)
from transcriber.transcripts.models import Segment


def quality_warnings(audio: dict, segments: list[Segment], *, vad_removed_all: bool) -> list[str]:
    warnings = list(audio["warnings"])
    if not segments:
        warnings.append(VAD_REMOVED_ALL_WARNING if vad_removed_all else NO_SPEECH_WARNING)
    if any(not s.words or any(w.start == w.end for w in s.words) for s in segments):
        warnings.append(UNCERTAIN_TIMING_WARNING)
    rms_dbfs = analysis_signal(audio)["rms_dbfs"]
    if rms_dbfs is not None and rms_dbfs < LOW_AVERAGE_LEVEL_DBFS:
        warnings.append(LOW_LEVEL_WARNING)
    if any(
        (s.provider_start is not None and s.start < s.provider_start)
        or (s.provider_end is not None and s.end > s.provider_end)
        for s in segments
    ):
        warnings.append(SEGMENT_ENVELOPE_WARNING)
    return warnings
