import numpy as np

from transcriber.audio.constants import (
    MAX_BACKWARD_JUMP_SECONDS,
    MISSING_TIMESTAMPS_WARNING,
    PCM_DTYPE,
    SAMPLE_RATE,
)
from transcriber.audio.statistics import SignalStatistics
from transcriber.diagnostics.messages import DURATION_LIMIT, TIMELINE_BROKEN
from transcriber.errors import TranscriptionError


class TimelineWriter:
    def __init__(self, output, origin: float, max_duration: float):
        self.output = output
        self.origin = origin
        self.max_samples = int(max_duration * SAMPLE_RATE)
        self.statistics = SignalStatistics()
        self.gap_samples = 0
        self.warnings = []

    def write_samples(self, values: np.ndarray) -> None:
        if self.statistics.samples + len(values) > self.max_samples:
            raise TranscriptionError(DURATION_LIMIT)
        self.statistics.observe(values)
        self.output.writeframesraw(values.astype(PCM_DTYPE, copy=False).tobytes())

    def fill_gap(self, count: int) -> None:
        if self.statistics.samples + count > self.max_samples:
            raise TranscriptionError(DURATION_LIMIT)
        self.gap_samples += count
        while count:
            block_size = min(count, SAMPLE_RATE)
            self.write_samples(np.zeros(block_size, dtype=np.int16))
            count -= block_size

    def frame_position(self, frame) -> int:
        if frame.pts is not None and frame.time_base is not None:
            return round((float(frame.pts * frame.time_base) - self.origin) * SAMPLE_RATE)
        if MISSING_TIMESTAMPS_WARNING not in self.warnings:
            self.warnings.append(MISSING_TIMESTAMPS_WARNING)
        return self.statistics.samples

    def consume(self, frame) -> None:
        values = frame.to_ndarray().reshape(-1)
        target = self.frame_position(frame)
        if target < 0:
            values = values[min(-target, len(values)) :]
            target = 0
        difference = target - self.statistics.samples
        if difference > 0:
            self.fill_gap(difference)
        elif difference < 0:
            if difference < -int(MAX_BACKWARD_JUMP_SECONDS * SAMPLE_RATE):
                raise TranscriptionError(TIMELINE_BROKEN)
            values = values[-difference:]
        self.write_samples(values)
