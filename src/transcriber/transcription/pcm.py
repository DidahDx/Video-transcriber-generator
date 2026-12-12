import wave
from collections.abc import Iterator
from contextlib import contextmanager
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


@contextmanager
def open_prepared_audio(path: Path) -> Iterator[wave.Wave_read]:
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (
            PCM_CHANNELS,
            PCM_SAMPLE_WIDTH,
            SAMPLE_RATE,
        ):
            raise TranscriptionError(DECODE_FAILED)
        yield audio


def read_prepared_samples(audio: wave.Wave_read, start: int, end: int) -> np.ndarray:
    """Read only the requested PCM samples into the engine's float32 waveform."""
    audio.setpos(start)
    samples = np.empty(end - start, dtype=np.float32)
    position = 0
    while position < len(samples):
        remaining = len(samples) - position
        block = audio.readframes(min(remaining, SAMPLE_RATE * INFERENCE_AUDIO_BLOCK_SECONDS))
        if not block or len(block) % PCM_SAMPLE_WIDTH:
            raise TranscriptionError(DECODE_FAILED)
        values = np.frombuffer(block, dtype=PCM_DTYPE)
        next_position = position + len(values)
        np.divide(values, PCM_SCALE, out=samples[position:next_position], dtype=samples.dtype)
        position = next_position
    return samples
