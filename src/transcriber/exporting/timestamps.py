import math

from transcriber.diagnostics.messages import TIMESTAMP_INVALID
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import (
    MILLISECONDS_PER_HOUR,
    MILLISECONDS_PER_MINUTE,
    MILLISECONDS_PER_SECOND,
    VTT_TIMESTAMP_SEPARATOR,
)


def timestamp(seconds: float, separator: str = VTT_TIMESTAMP_SEPARATOR) -> str:
    if not math.isfinite(seconds) or seconds < 0:
        raise TranscriptionError(TIMESTAMP_INVALID)
    milliseconds = round(seconds * MILLISECONDS_PER_SECOND)
    hours, milliseconds = divmod(milliseconds, MILLISECONDS_PER_HOUR)
    minutes, milliseconds = divmod(milliseconds, MILLISECONDS_PER_MINUTE)
    seconds, milliseconds = divmod(milliseconds, MILLISECONDS_PER_SECOND)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}{separator}{milliseconds:03d}"
