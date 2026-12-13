import wave
from pathlib import Path

import numpy as np

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.audio.prepare import prepare_audio
from transcriber.diagnostics.messages import VOCAL_SEPARATION_FAILED, VOCAL_TRACK_LIMIT
from transcriber.errors import TranscriptionError
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.windows import selected_audio_range
from transcriber.vocals.constants import (
    MAX_TIMELINE_DIFFERENCE_SECONDS,
    MAX_TRACK_SECONDS,
    MODEL_PCM,
    STEREO_FILENAME,
)
from transcriber.vocals.regions import VocalPlan, plan_vocal_ranges
from transcriber.vocals.separator import load_separator, scan_energy


def plan_song(
    source: Path,
    prepared: Path,
    stream: int,
    max_duration: float,
    hls_playback_duration: float | None,
    settings: RecognitionSettings,
    progress,
) -> VocalPlan:
    with open_prepared_audio(prepared) as mono:
        frames = mono.getnframes()
    if frames > MAX_TRACK_SECONDS * SAMPLE_RATE:
        raise TranscriptionError(VOCAL_TRACK_LIMIT)
    selected = selected_audio_range(frames, settings)
    stereo = prepared.with_name(STEREO_FILENAME)
    rate = MODEL_PCM.sample_rate
    try:
        progress.update("separating_vocals", "Loading the offline vocal separator…")
        session = load_separator(settings.model_dir, settings.cpu_threads)
        prepare_audio(
            source,
            stereo,
            stream,
            min(max_duration, MAX_TRACK_SECONDS),
            progress,
            hls_playback_duration=hls_playback_duration,
            pcm=MODEL_PCM,
        )
        with wave.open(str(stereo), "rb") as audio:
            if (
                abs(audio.getnframes() / rate - frames / SAMPLE_RATE)
                > MAX_TIMELINE_DIFFERENCE_SECONDS
            ):
                raise ValueError("Stereo and recognition audio have different durations")
            first = min(audio.getnframes(), round(selected.start * rate / SAMPLE_RATE))
            last = min(audio.getnframes(), round(selected.end * rate / SAMPLE_RATE))
            progress.update("separating_vocals", "Scanning song vocals and accompaniment…")
            energy = list(scan_energy(session, audio, first, last, progress))
        if not energy:
            return VocalPlan((selected,), (), "no_clear_vocal_activity")
        vocals, backing = zip(*energy, strict=True)
        return plan_vocal_ranges(selected, np.concatenate(vocals), np.concatenate(backing))
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(VOCAL_SEPARATION_FAILED) from exc
    finally:
        stereo.unlink(missing_ok=True)
