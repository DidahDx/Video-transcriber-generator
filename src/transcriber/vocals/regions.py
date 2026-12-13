from dataclasses import dataclass

import numpy as np

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.transcription.windows import SampleRange
from transcriber.vocals.constants import (
    FRAME_SECONDS,
    MAX_QUIET_VOCAL_RMS,
    MAX_VOCAL_TO_MUSIC_RATIO,
    MIN_ACCOMPANIMENT_RMS,
    MIN_GAP_SECONDS,
    MODEL_REPOSITORY,
    MODEL_REVISION,
    MODEL_SHA256,
    PADDING_SECONDS,
    RELATIVE_VOCAL_FLOOR,
)

INSTRUMENTAL_FRAME_MIN = round(MIN_GAP_SECONDS / FRAME_SECONDS)


@dataclass(frozen=True)
class VocalPlan:
    ranges: tuple[SampleRange, ...]
    gaps: tuple[SampleRange, ...]
    fallback: str | None = None

    def metadata(self) -> dict:
        return {
            "method": "htdemucs_vocal_energy",
            "model_revision": MODEL_REVISION,
            "model_repository": MODEL_REPOSITORY,
            "model_sha256": MODEL_SHA256,
            "fallback": self.fallback,
            "likely_instrumental_intervals": [
                {"start": gap.start / SAMPLE_RATE, "end": gap.end / SAMPLE_RATE}
                for gap in self.gaps
            ],
        }


def plan_vocal_ranges(selected: SampleRange, vocals: np.ndarray, backing: np.ndarray) -> VocalPlan:
    peak = float(np.max(vocals, initial=0))
    if peak <= MAX_QUIET_VOCAL_RMS:
        return VocalPlan((selected,), (), "no_clear_vocal_activity")
    threshold = min(peak * RELATIVE_VOCAL_FLOOR, MAX_QUIET_VOCAL_RMS)
    quiet = (vocals < threshold) & (vocals < backing * MAX_VOCAL_TO_MUSIC_RATIO)
    changes = np.flatnonzero(
        np.diff(np.r_[False, quiet & (backing >= MIN_ACCOMPANIMENT_RMS), False])
    )
    ranges = []
    gaps = []
    rate = SAMPLE_RATE
    cursor = selected.start
    for first, last in zip(changes[::2], changes[1::2], strict=True):
        if last - first < INSTRUMENTAL_FRAME_MIN:
            continue
        # Keep a margin for weak lyrics on both sides of a boundary.
        start = selected.start + round((first * FRAME_SECONDS + PADDING_SECONDS) * rate)
        end = min(
            selected.end, selected.start + round((last * FRAME_SECONDS - PADDING_SECONDS) * rate)
        )
        if start >= end:
            continue
        ranges.append(SampleRange(cursor, start))
        gaps.append(SampleRange(start, end))
        cursor = end
    if cursor < selected.end:
        ranges.append(SampleRange(cursor, selected.end))
    return VocalPlan(tuple(ranges), tuple(gaps))
