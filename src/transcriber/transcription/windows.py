import wave
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import AUDIO_RANGE_INVALID
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import (
    WINDOW_CONTEXT_SECONDS,
    WINDOW_CUT_PROBE_SECONDS,
    WINDOW_CUT_SEARCH_SECONDS,
)
from transcriber.transcription.pcm import read_prepared_samples
from transcriber.transcription.settings import RecognitionSettings

CONTEXT_SAMPLES = WINDOW_CONTEXT_SECONDS * SAMPLE_RATE
CUT_SEARCH_SAMPLES = WINDOW_CUT_SEARCH_SECONDS * SAMPLE_RATE
CUT_PROBE_SAMPLES = round(WINDOW_CUT_PROBE_SECONDS * SAMPLE_RATE)


@dataclass(frozen=True)
class SampleRange:
    start: int
    end: int

    @property
    def seconds(self) -> float:
        return (self.end - self.start) / SAMPLE_RATE


@dataclass(frozen=True)
class InferenceWindow:
    owned: SampleRange
    context: SampleRange

    def owns(self, start: float, end: float) -> bool:
        midpoint = (start + end) * SAMPLE_RATE / 2
        if self.context.start < self.owned.start and midpoint < self.owned.start:
            return False
        return self.context.end == self.owned.end or midpoint < self.owned.end


def selected_audio_range(frame_count: int, settings: RecognitionSettings) -> SampleRange:
    duration = frame_count / SAMPLE_RATE
    end_seconds = duration if settings.end_seconds is None else settings.end_seconds
    if not 0 <= settings.start_seconds < end_seconds <= duration:
        raise TranscriptionError(AUDIO_RANGE_INVALID)
    start = round(settings.start_seconds * SAMPLE_RATE)
    end = round(end_seconds * SAMPLE_RATE)
    if start >= end:
        raise TranscriptionError(AUDIO_RANGE_INVALID)
    return SampleRange(start, end)


def quiet_cut(audio: wave.Wave_read, target: int) -> int:
    """Find a quiet boundary before the hard window limit using a small PCM probe."""
    first = target - CUT_SEARCH_SAMPLES
    samples = read_prepared_samples(audio, first, target + CUT_PROBE_SAMPLES // 2)
    centers = range(CUT_SEARCH_SAMPLES, CUT_PROBE_SAMPLES // 2 - 1, -CUT_PROBE_SAMPLES)
    half_width = CUT_PROBE_SAMPLES // 2
    candidates = []
    for center in centers:
        block = samples[center - half_width : center + half_width]
        candidates.append((float(np.dot(block, block)), -center))
    _, negative_center = min(candidates)
    return first - negative_center


def inference_windows(
    audio: wave.Wave_read, selected: SampleRange, window_seconds: int
) -> Iterator[InferenceWindow]:
    start = selected.start
    window_samples = window_seconds * SAMPLE_RATE
    while start < selected.end:
        nominal_end = min(start + window_samples, selected.end)
        end = nominal_end
        if nominal_end + CUT_PROBE_SAMPLES // 2 < selected.end:
            end = quiet_cut(audio, nominal_end)
        yield InferenceWindow(
            owned=SampleRange(start, end),
            context=SampleRange(
                max(selected.start, start - CONTEXT_SAMPLES),
                min(selected.end, end + CONTEXT_SAMPLES),
            ),
        )
        start = end
