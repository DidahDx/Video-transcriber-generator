from dataclasses import dataclass
from pathlib import Path

from transcriber.transcription.constants import (
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_CPU_THREADS,
    DEFAULT_DEVICE,
    DEFAULT_MODEL,
    DEFAULT_MODEL_CACHE,
    DEFAULT_WINDOW_SECONDS,
    SONG_SILENCE_THRESHOLD_SECONDS,
)


@dataclass(frozen=True)
class RecognitionSettings:
    model: str = DEFAULT_MODEL
    model_dir: Path = DEFAULT_MODEL_CACHE
    language: str | None = None
    device: str = DEFAULT_DEVICE
    compute_type: str = DEFAULT_COMPUTE_TYPE
    cpu_threads: int = DEFAULT_CPU_THREADS
    vad: bool = True
    initial_prompt: str | None = None
    window_seconds: int = DEFAULT_WINDOW_SECONDS
    start_seconds: float = 0
    end_seconds: float | None = None
    model_revision: str | None = None
    mixed_language: bool = False
    song: bool = False
    hotwords: str | None = None
    song_silence_guard: bool = False

    @property
    def silence_threshold(self) -> float | None:
        return SONG_SILENCE_THRESHOLD_SECONDS if self.song and self.song_silence_guard else None
