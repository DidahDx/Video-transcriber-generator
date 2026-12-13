import math
from dataclasses import dataclass

import numpy as np

from transcriber.audio.constants import (
    DECIBEL_MULTIPLIER,
    DECIBEL_ROUND_DIGITS,
    LOW_LEVEL_POWER_THRESHOLD,
    NEAR_FULL_SCALE_THRESHOLD,
    PCM_SCALE,
    SAMPLE_RATE,
    SECONDS_ROUND_DIGITS,
)


def decibels(value: float) -> float | None:
    return round(DECIBEL_MULTIPLIER * math.log10(value), DECIBEL_ROUND_DIGITS) if value else None


def analysis_signal(audio: dict) -> dict:
    return audio.get("selected_signal") or audio.get("enhancement", {}).get("signal", audio)


@dataclass
class SignalStatistics:
    samples: int = 0
    sum_squares: float = 0.0
    peak: float = 0.0
    near_full_scale: int = 0
    low_level_samples: int = 0

    def observe(self, values: np.ndarray) -> None:
        if not len(values):
            return
        normalized = values.astype(np.float64) / PCM_SCALE
        power_sum = float(np.dot(normalized, normalized))
        self.samples += len(values)
        self.sum_squares += power_sum
        self.peak = max(self.peak, float(np.max(np.abs(normalized))))
        self.near_full_scale += int(
            np.count_nonzero(np.abs(normalized) >= NEAR_FULL_SCALE_THRESHOLD)
        )
        if power_sum / len(values) < LOW_LEVEL_POWER_THRESHOLD:
            self.low_level_samples += len(values)

    def metadata(self) -> dict:
        return {
            "duration_seconds": self.samples / SAMPLE_RATE,
            "rms_dbfs": decibels(math.sqrt(self.sum_squares / self.samples)),
            "peak_dbfs": decibels(self.peak),
            "near_full_scale_fraction": self.near_full_scale / self.samples,
            "low_level_frame_seconds": round(
                self.low_level_samples / SAMPLE_RATE, SECONDS_ROUND_DIGITS
            ),
            "digitally_silent": self.peak == 0,
            "signal_statistics_basis": "decoded_mono_16khz_pcm",
        }
