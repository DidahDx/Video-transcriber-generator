from pathlib import Path

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import INFERENCE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import engine_metadata
from transcriber.transcription.constants import SILENT_AUDIO_WARNING
from transcriber.transcription.inference import WindowRecognition, recognize_windows
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.quality import quality_warnings
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.windows import selected_audio_range
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def transcribe_audio(
    audio_path: Path, source: dict, audio: dict, settings: RecognitionSettings, progress
) -> Transcript:
    metadata = engine_metadata(settings)
    try:
        with open_prepared_audio(audio_path) as prepared:
            selected = selected_audio_range(prepared.getnframes(), settings)
            if audio["digitally_silent"]:
                metadata["inference_skipped"] = True
                result = WindowRecognition()
            else:
                result = recognize_windows(prepared, selected, settings, progress, metadata)
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(INFERENCE_FAILED) from exc
    if selected.start or settings.end_seconds is not None:
        audio = {
            **audio,
            "transcription_range": {
                "start_seconds": selected.start / SAMPLE_RATE,
                "end_seconds": selected.end / SAMPLE_RATE,
            },
        }

    if metadata.get("inference_skipped", False):
        warnings = [*audio["warnings"], SILENT_AUDIO_WARNING]
    else:
        warnings = quality_warnings(
            audio, result.segments, vad_removed_all=settings.vad and result.vad_seconds == 0
        )
    transcript = Transcript(
        source,
        audio,
        metadata,
        result.language or settings.language or "und",
        result.language_probability if not metadata.get("inference_skipped") else 0.0,
        result.segments,
        warnings,
    )
    validate_transcript(transcript)
    return transcript
