from pathlib import Path

from transcriber.audio.range_statistics import report_selected_audio
from transcriber.audio.statistics import analysis_signal
from transcriber.diagnostics.messages import INFERENCE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import engine_metadata
from transcriber.transcription.constants import SILENT_AUDIO_WARNING
from transcriber.transcription.inference import WindowRecognition, recognize_windows
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.quality import quality_warnings
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.windows import inference_windows, selected_audio_range
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript
from transcriber.vocals.constants import MAX_GUIDED_WINDOW_SECONDS
from transcriber.vocals.regions import VocalPlan

VOCAL_FALLBACK_WARNING = "The vocal scan could not guide recognition. Standard Song mode was used."


def recognize_song(prepared, selected, settings, progress, metadata, plan: VocalPlan):
    metadata["vocal_detection"] = details = plan.metadata()
    if plan.fallback:
        return recognize_windows(prepared, selected, settings, progress, metadata)
    seconds = min(settings.window_seconds, MAX_GUIDED_WINDOW_SECONDS)
    windows = (
        window for region in plan.ranges for window in inference_windows(prepared, region, seconds)
    )
    result = recognize_windows(prepared, selected, settings, progress, metadata, windows=windows)
    if result.segments:
        metadata["inference_window_seconds"] = seconds
        return result
    details["fallback"] = "no_lyrics_in_guided_pass"
    metadata.pop("inference_skipped", None)
    progress.update("transcribing", "Retrying the full song mix…")
    return recognize_windows(prepared, selected, settings, progress, metadata)


def transcribe_audio(
    audio_path: Path,
    source: dict,
    audio: dict,
    settings: RecognitionSettings,
    progress,
    *,
    vocal_plan: VocalPlan | None = None,
) -> Transcript:
    metadata = engine_metadata(settings)
    try:
        with open_prepared_audio(audio_path) as prepared:
            selected = selected_audio_range(prepared.getnframes(), settings)
            if selected.start or settings.end_seconds is not None:
                audio = report_selected_audio(prepared, audio, selected.start, selected.end)
            if analysis_signal(audio)["digitally_silent"]:
                metadata["inference_skipped"] = True
                result = WindowRecognition()
            elif vocal_plan is not None:
                result = recognize_song(
                    prepared, selected, settings, progress, metadata, vocal_plan
                )
            else:
                result = recognize_windows(prepared, selected, settings, progress, metadata)
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(INFERENCE_FAILED) from exc
    if metadata.get("inference_skipped", False):
        warnings = [*audio["warnings"], SILENT_AUDIO_WARNING]
    else:
        warnings = quality_warnings(
            audio, result.segments, vad_removed_all=settings.vad and result.vad_seconds == 0
        )
    if metadata.get("vocal_detection", {}).get("fallback"):
        warnings.append(VOCAL_FALLBACK_WARNING)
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
