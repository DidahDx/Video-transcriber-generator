from importlib.metadata import version

from faster_whisper import WhisperModel

from transcriber.diagnostics.messages import MODEL_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import (
    BEAM_SIZE,
    ENGINE_DISTRIBUTION,
    SEGMENT_TIMING_METHOD,
    WORD_TIMING_METHOD,
)
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Segment, Word


def engine_metadata(settings: RecognitionSettings) -> dict:
    return {
        "name": ENGINE_DISTRIBUTION,
        "version": version(ENGINE_DISTRIBUTION),
        "model": settings.model,
        "device_requested": settings.device,
        "compute_type_requested": settings.compute_type,
        "word_timing_method": WORD_TIMING_METHOD,
        "segment_timing_method": SEGMENT_TIMING_METHOD,
        "forced_alignment": False,
        "vad": "silero" if settings.vad else None,
        "beam_size": BEAM_SIZE,
        "speaker_diarization": False,
    }


def load_model(settings: RecognitionSettings):
    try:
        return WhisperModel(
            settings.model,
            device=settings.device,
            compute_type=settings.compute_type,
            cpu_threads=settings.cpu_threads,
            download_root=str(settings.model_dir),
        )
    except Exception as exc:
        raise TranscriptionError(MODEL_FAILED) from exc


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
