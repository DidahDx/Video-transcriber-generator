import wave
from pathlib import Path

import numpy as np

from transcriber.audio.constants import PCM_CHANNELS, PCM_DTYPE, PCM_SAMPLE_WIDTH, PCM_SCALE

WAVEFORM_BARS = 512
WAVEFORM_READ_FRAMES = 65_536


def waveform_peaks(path: Path) -> list[float]:
    """Return evenly spaced peak magnitudes from the analyzed PCM timeline."""
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth()) != (PCM_CHANNELS, PCM_SAMPLE_WIDTH):
            return []
        frames = audio.getnframes()
        bins = min(WAVEFORM_BARS, frames)
        return [
            bucket_peak(audio, frames * (index + 1) // bins - frames * index // bins)
            for index in range(bins)
        ]


def bucket_peak(audio: wave.Wave_read, frames: int) -> float:
    peak = 0
    while frames:
        samples = np.frombuffer(
            audio.readframes(min(frames, WAVEFORM_READ_FRAMES)), dtype=PCM_DTYPE
        )
        if not samples.size:
            raise wave.Error("Incomplete waveform audio")
        peak = max(peak, -int(samples.min()), int(samples.max()))
        frames -= samples.size
    return peak / PCM_SCALE
