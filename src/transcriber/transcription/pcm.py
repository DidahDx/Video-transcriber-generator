import wave
from pathlib import Path

import numpy as np

from transcriber.audio.constants import (
    PCM_CHANNELS,
    PCM_DTYPE,
    PCM_SAMPLE_WIDTH,
    PCM_SCALE,
    SAMPLE_RATE,
)
from transcriber.diagnostics.messages import DECODE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import INFERENCE_AUDIO_BLOCK_SECONDS


def load_prepared_samples(path: Path) -> np.ndarray:
    """Read our canonical PCM in blocks, bypassing provider-specific media decoding."""
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (
            PCM_CHANNELS,
            PCM_SAMPLE_WIDTH,
            SAMPLE_RATE,
        ):
            raise TranscriptionError(DECODE_FAILED)
        samples = np.empty(audio.getnframes(), dtype=np.float32)
        position = 0
        while block := audio.readframes(SAMPLE_RATE * INFERENCE_AUDIO_BLOCK_SECONDS):
            values = np.frombuffer(block, dtype=PCM_DTYPE)
            end = position + len(values)
            np.divide(values, PCM_SCALE, out=samples[position:end], dtype=samples.dtype)
            position = end
        if position != len(samples):
            raise TranscriptionError(DECODE_FAILED)
    return samples
