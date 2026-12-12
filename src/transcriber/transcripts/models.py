from dataclasses import dataclass, field
from typing import Any

from transcriber.transcripts.provenance import audio_generation


@dataclass
class Word:
    text: str
    start: float
    end: float
    probability: float | None = None


@dataclass
class Segment:
    start: float
    end: float
    text: str
    words: list[Word] = field(default_factory=list)
    avg_logprob: float | None = None
    no_speech_probability: float | None = None
    provider_start: float | None = None
    provider_end: float | None = None
    timing_method: str | None = None


@dataclass
class Transcript:
    source: dict[str, Any]
    audio: dict[str, Any]
    engine: dict[str, Any]
    language: str
    language_probability: float | None
    segments: list[Segment]
    warnings: list[str] = field(default_factory=list)
    run: dict[str, Any] = field(default_factory=dict)
    generation: dict[str, Any] = field(default_factory=audio_generation)
    alignment: dict[str, Any] | None = None
    subtitle_quality: dict[str, Any] | None = None
