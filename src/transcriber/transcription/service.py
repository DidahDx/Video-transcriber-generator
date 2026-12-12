from pathlib import Path

from transcriber.diagnostics.messages import INFERENCE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import convert_segment, engine_metadata, load_model
from transcriber.transcription.constants import (
    BEAM_SIZE,
    SILENT_AUDIO_WARNING,
    VAD_MIN_SILENCE_MS,
)
from transcriber.transcription.pcm import load_prepared_samples
from transcriber.transcription.quality import quality_warnings
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def recognize_segments(
    model, audio_path: Path, duration: float, settings: RecognitionSettings, progress
):
    progress.update(
        "transcribing", "Detecting speech and transcribing audio…", 0, duration, "audio_seconds"
    )
    stream, info = model.transcribe(
        load_prepared_samples(audio_path),
        language=settings.language,
        beam_size=BEAM_SIZE,
        word_timestamps=True,
        vad_filter=settings.vad,
        vad_parameters={"min_silence_duration_ms": VAD_MIN_SILENCE_MS} if settings.vad else None,
        condition_on_previous_text=False,
        initial_prompt=settings.initial_prompt,
    )
    segments = []
    for segment in stream:
        if not segment.text.strip():
            continue
        segments.append(convert_segment(segment))
        progress.update(
            "transcribing",
            "Transcribing audio and estimating word timestamps…",
            segment.end,
            duration,
            "audio_seconds",
        )
    return segments, info


def transcribe_audio(
    audio_path: Path, source: dict, audio: dict, settings: RecognitionSettings, progress
) -> Transcript:
    metadata = engine_metadata(settings)
    if audio["digitally_silent"]:
        metadata["inference_skipped"] = True
        return Transcript(
            source,
            audio,
            metadata,
            settings.language or "und",
            0.0,
            [],
            [*audio["warnings"], SILENT_AUDIO_WARNING],
        )
    progress.update(
        "loading_model", f"Loading model {settings.model}; first use downloads weights…"
    )
    model = load_model(settings)
    metadata.update(device=model.model.device, compute_type=model.model.compute_type)
    try:
        segments, info = recognize_segments(
            model,
            audio_path,
            audio["duration_seconds"],
            settings,
            progress,
        )
    except Exception as exc:
        raise TranscriptionError(INFERENCE_FAILED) from exc
    transcript = Transcript(
        source,
        audio,
        metadata,
        info.language,
        info.language_probability,
        segments,
        quality_warnings(audio, segments),
    )
    transcript.engine["duration_after_vad_seconds"] = getattr(info, "duration_after_vad", None)
    validate_transcript(transcript)
    return transcript
