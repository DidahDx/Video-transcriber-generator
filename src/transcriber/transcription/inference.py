import wave
from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import TIMESTAMP_INVALID
from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import convert_segment, load_model, vad_provenance
from transcriber.transcription.constants import (
    BEAM_SIZE,
    VAD_MIN_SILENCE_MS,
    WINDOW_CONTEXT_SECONDS,
)
from transcriber.transcription.pcm import read_prepared_samples
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.stitching import SongBoundary, append_window, owned_segment
from transcriber.transcription.windows import InferenceWindow, SampleRange, inference_windows
from transcriber.transcripts.models import Segment
from transcriber.transcripts.validation import validate_boundary, validate_words


@dataclass
class WindowRecognition:
    segments: list[Segment] = field(default_factory=list)
    language: str | None = None
    language_probability: float | None = None
    vad_seconds: float | None = 0.0
    window_count: int = 0

    def accept(self, segments: list[Segment], info) -> None:
        if self.language is None or (segments and not self.segments):
            self.language = info.language
            self.language_probability = info.language_probability
        duration = getattr(info, "duration_after_vad", None)
        self.vad_seconds = (
            self.vad_seconds + duration
            if self.vad_seconds is not None and duration is not None
            else None
        )
        append_window(self.segments, segments)

    def report(self, metadata: dict, settings: RecognitionSettings, selected: SampleRange) -> None:
        metadata.update(
            inference_window_seconds=settings.window_seconds,
            inference_window_count=self.window_count,
            inference_window_context_seconds=WINDOW_CONTEXT_SECONDS if self.window_count > 1 else 0,
        )
        if not settings.vad and not metadata.get("inference_skipped"):
            metadata["duration_after_vad_seconds"] = selected.seconds
        elif self.window_count <= 1 or self.vad_seconds == 0:
            metadata["duration_after_vad_seconds"] = self.vad_seconds
        else:
            # The engine's reported durations include context shared with neighbouring windows.
            metadata["duration_after_vad_seconds"] = None


def recognize_window(model, samples, window: InferenceWindow, settings, language, boundary=None):
    stream, info = model.transcribe(
        samples,
        language=language,
        beam_size=BEAM_SIZE,
        word_timestamps=True,
        vad_filter=settings.vad,
        vad_parameters={"min_silence_duration_ms": VAD_MIN_SILENCE_MS} if settings.vad else None,
        condition_on_previous_text=settings.song,
        multilingual=settings.mixed_language,
        initial_prompt=settings.initial_prompt,
        hotwords=settings.hotwords,
        hallucination_silence_threshold=settings.silence_threshold,
    )
    segments = []
    previous_start = 0.0
    for provider_segment in stream:
        if not provider_segment.text.strip():
            continue
        segment = convert_segment(provider_segment)
        validate_boundary(segment.start, segment.end, window.context.seconds)
        if segment.start < previous_start:
            raise TranscriptionError(TIMESTAMP_INVALID)
        validate_words(segment, window.context.seconds)
        previous_start = segment.start
        owned = owned_segment(segment, window, boundary)
        if owned is not None:
            segments.append(owned)
    return segments, info


def recognize_windows(
    audio: wave.Wave_read,
    selected: SampleRange,
    settings: RecognitionSettings,
    progress,
    metadata,
    *,
    windows: Iterator[InferenceWindow] | None = None,
) -> WindowRecognition:
    result = WindowRecognition()
    boundary = SongBoundary() if settings.song else None
    model = None
    if windows is None:
        windows = inference_windows(audio, selected, settings.window_seconds)
    for window in windows:
        result.window_count += 1
        samples = read_prepared_samples(audio, window.context.start, window.context.end)
        if np.any(samples):
            if model is None:
                progress.update("loading_model", "Checking the selected speech model…")
                model, provenance = load_model(settings, progress)
                metadata.update(
                    device=model.model.device,
                    compute_type=model.model.compute_type,
                    model_provenance=provenance,
                    vad_provenance=vad_provenance() if settings.vad else None,
                )
            language = settings.language
            if not settings.mixed_language and result.segments:
                language = language or result.language
            progress.update(
                "transcribing",
                "Transcribing audio windows…",
                (window.owned.start - selected.start) / SAMPLE_RATE,
                selected.seconds,
                "audio_seconds",
            )
            segments, info = recognize_window(model, samples, window, settings, language, boundary)
            result.accept(segments, info)
        del samples
        progress.update(
            "transcribing",
            "Processed audio window…",
            (window.owned.end - selected.start) / SAMPLE_RATE,
            selected.seconds,
            "audio_seconds",
        )
    if model is None:
        metadata["inference_skipped"] = True
    if result.window_count > 1:
        result.segments.sort(key=lambda segment: segment.start)
    result.report(metadata, settings, selected)
    return result
