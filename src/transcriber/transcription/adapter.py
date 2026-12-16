import hashlib
from importlib.metadata import version
from pathlib import Path

from faster_whisper import WhisperModel
from faster_whisper.utils import get_assets_path

from transcriber.diagnostics.messages import MODEL_DEVICE_UNAVAILABLE, MODEL_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import (
    BEAM_SIZE,
    ENGINE_DISTRIBUTION,
    SEGMENT_TIMING_METHOD,
    VAD_MODEL_FILENAME,
    WORD_TIMING_METHOD,
)
from transcriber.transcription.model_capacity import cuda_is_available
from transcriber.transcription.model_source import resolve_model_source
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Segment, Word


def language_detection_mode(settings: RecognitionSettings) -> str:
    if settings.language is not None:
        return "explicit"
    return "per_window" if settings.mixed_language else "first_speech_window"


def engine_metadata(settings: RecognitionSettings) -> dict:
    return {
        "name": ENGINE_DISTRIBUTION,
        "version": version(ENGINE_DISTRIBUTION),
        "model": settings.model,
        "hallucination_silence_threshold_seconds": settings.silence_threshold,
        "hotwords_enabled": bool(settings.hotwords),
        "audio_profile": "song" if settings.song else "speech",
        "model_provenance": None,
        "device_requested": settings.device,
        "compute_type_requested": settings.compute_type,
        "word_timing_method": WORD_TIMING_METHOD,
        "segment_timing_method": SEGMENT_TIMING_METHOD,
        "forced_alignment": False,
        "vad": "silero" if settings.vad else None,
        "vad_provenance": None,
        "beam_size": BEAM_SIZE,
        "condition_on_previous_text": settings.song,
        "language_detection": language_detection_mode(settings),
        "speaker_diarization": False,
    }


def load_model(settings: RecognitionSettings, progress=None):
    try:
        if settings.device == "cuda" and not cuda_is_available():
            raise TranscriptionError(MODEL_DEVICE_UNAVAILABLE)
        source = resolve_model_source(settings, progress)
        if progress is not None:
            progress.update("initializing_model", "Loading the model into memory…")
        model = WhisperModel(
            str(source.path),
            device=settings.device,
            compute_type=settings.compute_type,
            cpu_threads=settings.cpu_threads,
            download_root=str(settings.model_dir),
        )
        tokenizer = model.hf_tokenizer.to_str().encode("utf-8")
        provenance = {
            **source.provenance,
            "tokenizer_sha256": hashlib.sha256(tokenizer).hexdigest(),
        }
        return model, provenance
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(MODEL_FAILED) from exc


def vad_provenance() -> dict:
    asset = Path(get_assets_path()) / VAD_MODEL_FILENAME
    with asset.open("rb") as handle:
        checksum = hashlib.file_digest(handle, "sha256").hexdigest()
    return {"asset": asset.name, "sha256": checksum}


def convert_segment(segment) -> Segment:
    words = [
        Word(w.word, float(w.start), float(w.end), float(w.probability))
        for w in (segment.words or [])
    ]
    provider_start, provider_end = float(segment.start), float(segment.end)
    start = min([provider_start, *(word.start for word in words)])
    end = max([provider_end, *(word.end for word in words)])
    return Segment(
        start,
        end,
        segment.text.strip(),
        words,
        segment.avg_logprob,
        segment.no_speech_prob,
        provider_start,
        provider_end,
    )
