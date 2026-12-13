import numpy as np

from transcriber.audio.constants import (
    HLS_CLOCK_RESET_SECONDS,
    HLS_PLAYBACK_DURATION_TOLERANCE_SECONDS,
    MAX_BACKWARD_JUMP_SECONDS,
    MISSING_TIMESTAMPS_WARNING,
    PCM_CHANNELS,
    PCM_DTYPE,
    SAMPLE_RATE,
)
from transcriber.audio.statistics import SignalStatistics
from transcriber.diagnostics.messages import DURATION_LIMIT, TIMELINE_BROKEN
from transcriber.errors import TranscriptionError


class TimelineWriter:
    def __init__(
        self,
        output,
        origin: float,
        max_duration: float,
        *,
        hls_playback_duration: float | None = None,
        sample_rate: int = SAMPLE_RATE,
        channels: int = PCM_CHANNELS,
    ):
        self.output = output
        self.origin = origin
        self.rate = sample_rate
        self.channels = channels
        self.max_samples = int(max_duration * sample_rate)
        self.statistics = SignalStatistics()
        self.gap_samples = 0
        self.warnings = []
        self.hls_playback_duration = hls_playback_duration
        self.clock_adjustment = 0
        self.clock_resets = 0

    def write_samples(self, values: np.ndarray) -> None:
        if self.statistics.samples + len(values) > self.max_samples:
            raise TranscriptionError(DURATION_LIMIT)
        self.statistics.observe(values[:, 0])
        self.output.writeframesraw(values.astype(PCM_DTYPE, copy=False).tobytes())

    def fill_gap(self, count: int) -> None:
        if self.statistics.samples + count > self.max_samples:
            raise TranscriptionError(DURATION_LIMIT)
        self.gap_samples += count
        while count:
            block_size = min(count, self.rate)
            self.write_samples(np.zeros((block_size, self.channels), dtype=np.int16))
            count -= block_size

    def frame_position(self, frame) -> int:
        if frame.pts is not None and frame.time_base is not None:
            target = round((float(frame.pts * frame.time_base) - self.origin) * self.rate)
            return self.reconcile_hls_clock(target)
        if MISSING_TIMESTAMPS_WARNING not in self.warnings:
            self.warnings.append(MISSING_TIMESTAMPS_WARNING)
        return self.statistics.samples

    def reconcile_hls_clock(self, target: int) -> int:
        if self.hls_playback_duration is None or not self.statistics.samples:
            return target
        adjusted = target + self.clock_adjustment
        difference = adjusted - self.statistics.samples
        if difference < -HLS_CLOCK_RESET_SECONDS * self.rate:
            self.clock_adjustment -= difference
            self.clock_resets += 1
            return self.statistics.samples
        # A matching forward jump returns to the original clock. Keep ordinary gaps.
        tolerance = MAX_BACKWARD_JUMP_SECONDS * self.rate
        if self.clock_adjustment and abs(difference - self.clock_adjustment) <= tolerance:
            self.clock_adjustment = 0
            self.clock_resets += 1
            return target
        return adjusted

    def validate_hls_duration(self) -> None:
        if self.clock_resets and self.hls_playback_duration is not None:
            decoded = self.statistics.samples / self.rate
            if abs(decoded - self.hls_playback_duration) > HLS_PLAYBACK_DURATION_TOLERANCE_SECONDS:
                raise TranscriptionError(TIMELINE_BROKEN)

    def consume(self, frame) -> None:
        values = frame.to_ndarray().reshape(-1, self.channels)
        target = self.frame_position(frame)
        if target < 0:
            values = values[min(-target, len(values)) :]
            target = 0
        difference = target - self.statistics.samples
        if difference > 0:
            self.fill_gap(difference)
        elif difference < 0:
            if difference < -int(MAX_BACKWARD_JUMP_SECONDS * self.rate):
                raise TranscriptionError(TIMELINE_BROKEN)
            values = values[-difference:]
        self.write_samples(values)
