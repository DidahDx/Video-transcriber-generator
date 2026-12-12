import json
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from huggingface_hub import snapshot_download
from onnxruntime import InferenceSession, SessionOptions

from transcriber.alignment.constants import (
    ALIGNMENT_CPU_THREADS,
    CONTEXT_SECONDS,
    MODEL_FILENAME,
    MODEL_REPO,
    MODEL_REVISION,
    NORMALIZATION_EPSILON,
    RECEPTIVE_FIELD_SAMPLES,
    STRIDE_SAMPLES,
    VOCAB_FILENAME,
    WINDOW_SECONDS,
)
from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import ALIGNMENT_FAILED, ALIGNMENT_MODEL_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.pcm import read_prepared_samples
from transcriber.transcription.windows import SampleRange


@dataclass
class AcousticModel:
    session: InferenceSession
    vocab: dict[str, int]

    def emissions(self, audio: wave.Wave_read, selected: SampleRange):
        window = WINDOW_SECONDS * SAMPLE_RATE
        context = CONTEXT_SECONDS * SAMPLE_RATE
        scores, centers = [], []
        for start in range(selected.start, selected.end, window):
            end = min(start + window, selected.end)
            read_start = max(start - context, selected.start)
            read_end = min(end + context, selected.end)
            if read_end - read_start < RECEPTIVE_FIELD_SAMPLES:
                continue
            waveform = read_prepared_samples(audio, read_start, read_end)
            waveform -= waveform.mean()
            waveform /= np.sqrt(waveform.var() + NORMALIZATION_EPSILON)
            logits = self.session.run(["logits"], {"input_values": waveform[None, :]})[0][0]
            midpoint = (
                read_start + RECEPTIVE_FIELD_SAMPLES // 2 + np.arange(len(logits)) * STRIDE_SAMPLES
            )
            owned = (midpoint >= start) & (midpoint < end)
            scores.append(logits[owned])
            centers.append(midpoint[owned])
        if not scores:
            return np.empty((0, len(self.vocab)), dtype=np.float32), np.empty(0, dtype=int)
        logits = np.concatenate(scores)
        if not np.isfinite(logits).all():
            raise TranscriptionError(ALIGNMENT_FAILED)
        logits -= logits.max(axis=1, keepdims=True)
        logits -= np.log(np.exp(logits).sum(axis=1, keepdims=True))
        return logits, np.concatenate(centers)


def load_acoustic_model(cache: Path) -> AcousticModel:
    try:
        directory = Path(
            snapshot_download(
                MODEL_REPO,
                revision=MODEL_REVISION,
                cache_dir=cache,
                token=False,
                allow_patterns=[MODEL_FILENAME, VOCAB_FILENAME],
            )
        )
        vocab = json.loads((directory / VOCAB_FILENAME).read_text(encoding="utf-8"))
        options = SessionOptions()
        options.intra_op_num_threads = ALIGNMENT_CPU_THREADS
        session = InferenceSession(
            str(directory / MODEL_FILENAME),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
    except Exception as error:
        raise TranscriptionError(ALIGNMENT_MODEL_FAILED) from error
    return AcousticModel(session, vocab)
