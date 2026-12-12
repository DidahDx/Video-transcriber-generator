import math

from transcriber.diagnostics.messages import TIMESTAMP_INVALID
from transcriber.errors import TranscriptionError
from transcriber.transcripts.constants import (
    INFERENCE_END_TOLERANCE_SECONDS,
    WORD_ORDER_TOLERANCE_SECONDS,
    WORD_SEGMENT_TOLERANCE_SECONDS,
)
from transcriber.transcripts.models import Segment, Transcript


def validate_boundary(start: float, end: float, duration: float) -> None:
    if not (
        math.isfinite(start)
        and math.isfinite(end)
        and 0 <= start <= end <= duration + INFERENCE_END_TOLERANCE_SECONDS
    ):
        raise TranscriptionError(TIMESTAMP_INVALID)


def validate_words(segment: Segment, duration: float) -> None:
    previous = segment.start
    for word in segment.words:
        validate_boundary(word.start, word.end, duration)
        if (
            word.start < previous - WORD_ORDER_TOLERANCE_SECONDS
            or word.start < segment.start - WORD_SEGMENT_TOLERANCE_SECONDS
            or word.end > segment.end + WORD_SEGMENT_TOLERANCE_SECONDS
        ):
            raise TranscriptionError(TIMESTAMP_INVALID)
        previous = word.start


def validate_transcript(transcript: Transcript) -> None:
    duration = transcript.audio["duration_seconds"]
    previous = 0.0
    for segment in transcript.segments:
        validate_boundary(segment.start, segment.end, duration)
        if segment.start < previous:
            raise TranscriptionError(TIMESTAMP_INVALID)
        previous = segment.start
        validate_words(segment, duration)
