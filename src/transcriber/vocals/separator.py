import hashlib
import wave
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from transcriber.audio.constants import PCM_DTYPE, PCM_SCALE
from transcriber.diagnostics.messages import VOCAL_MODEL_INVALID, VOCAL_MODEL_MISSING
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import DEFAULT_MODEL_CACHE
from transcriber.vocals.constants import (
    CORE_SECONDS,
    FRAME_SECONDS,
    MODEL_BYTES,
    MODEL_FILENAME,
    MODEL_PCM,
    MODEL_SAMPLES,
    MODEL_SHA256,
    VOCAL_STEM_INDEX,
)

CORE_SAMPLES = CORE_SECONDS * MODEL_PCM.sample_rate
CONTEXT_SAMPLES = (MODEL_SAMPLES - CORE_SAMPLES) // 2
FRAME_SAMPLES = round(FRAME_SECONDS * MODEL_PCM.sample_rate)


def require_separator_file(cache: Path) -> Path:
    for directory in (cache, DEFAULT_MODEL_CACHE):
        checkpoint = directory / MODEL_FILENAME
        if checkpoint.is_file():
            return checkpoint
    raise TranscriptionError(VOCAL_MODEL_MISSING)


def load_separator(cache: Path, threads: int):
    import onnxruntime as ort

    try:
        with require_separator_file(cache).open("rb") as handle:
            weights = handle.read(MODEL_BYTES + 1)
    except FileNotFoundError as exc:
        raise TranscriptionError(VOCAL_MODEL_MISSING) from exc
    if len(weights) != MODEL_BYTES or hashlib.sha256(weights).hexdigest() != MODEL_SHA256:
        raise TranscriptionError(VOCAL_MODEL_INVALID)
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    return ort.InferenceSession(weights, sess_options=options, providers=["CPUExecutionProvider"])


def context_window(audio: wave.Wave_read, start: int) -> np.ndarray:
    first = max(0, start - CONTEXT_SAMPLES)
    leading = first - (start - CONTEXT_SAMPLES)
    audio.setpos(first)
    block = audio.readframes(MODEL_SAMPLES - leading)
    samples = np.frombuffer(block, dtype=PCM_DTYPE).reshape(-1, MODEL_PCM.channels).T
    mix = np.zeros((1, MODEL_PCM.channels, MODEL_SAMPLES), dtype=np.float32)
    np.divide(samples, PCM_SCALE, out=mix[0, :, leading : leading + samples.shape[1]])
    return mix


def frame_energy(samples: np.ndarray) -> np.ndarray:
    complete = samples.shape[1] // FRAME_SAMPLES * FRAME_SAMPLES
    blocks = samples[:, :complete].reshape(MODEL_PCM.channels, -1, FRAME_SAMPLES)
    return np.sqrt(np.mean(np.square(blocks), axis=(0, 2)))


def scan_energy(
    session, audio: wave.Wave_read, first: int, last: int, progress
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    rate = MODEL_PCM.sample_rate
    for start in range(first, last, CORE_SAMPLES):
        mix = context_window(audio, start)
        stems = session.run(["stems"], {"mix": mix})[0]
        if stems.shape != (1, 4, MODEL_PCM.channels, MODEL_SAMPLES):
            raise ValueError("Unexpected separator output shape")
        count = min(CORE_SAMPLES, last - start)
        core = slice(CONTEXT_SAMPLES, CONTEXT_SAMPLES + count)
        vocals = stems[0, VOCAL_STEM_INDEX, :, core]
        backing = mix[0, :, core] - vocals
        if not (np.isfinite(vocals).all() and np.isfinite(backing).all()):
            raise ValueError("Non-finite separator output")
        yield frame_energy(vocals), frame_energy(backing)
        progress.update(
            "separating_vocals",
            "Scanning song vocals and accompaniment…",
            (start + count - first) / rate,
            (last - first) / rate,
            "audio_seconds",
        )
