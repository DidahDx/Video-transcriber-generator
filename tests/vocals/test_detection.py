import wave
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from transcriber.audio.constants import PCM_DTYPE, PCM_SAMPLE_WIDTH, SAMPLE_RATE
from transcriber.audio.prepare import prepare_audio
from transcriber.cli.parser import parse_arguments
from transcriber.errors import TranscriptionError
from transcriber.transcription.windows import SampleRange
from transcriber.vocals.constants import MODEL_FILENAME, MODEL_PCM, MODEL_SAMPLES
from transcriber.vocals.regions import plan_vocal_ranges
from transcriber.vocals.separator import context_window, load_separator, require_separator_file
from transcriber.web.requests import JobRequest, WorkerParser, option_arguments
from transcriber.web.worker import build_parser


def test_instrumental_gap_keeps_original_time_and_quiet_vocals():
    selected = SampleRange(10 * SAMPLE_RATE, 17 * SAMPLE_RATE)
    vocals = np.r_[np.full(50, 0.05), np.zeros(200), np.full(100, 0.004)]
    plan = plan_vocal_ranges(selected, vocals, np.full_like(vocals, 0.2))

    assert plan.metadata()["likely_instrumental_intervals"] == [{"start": 11.65, "end": 14.35}]
    assert [(r.start / SAMPLE_RATE, r.end / SAMPLE_RATE) for r in plan.ranges] == [
        (10, 11.65),
        (14.35, 17),
    ]


def test_an_uncertain_track_remains_available_for_the_full_mix():
    selected = SampleRange(0, 5 * SAMPLE_RATE)
    plan = plan_vocal_ranges(selected, np.zeros(250), np.full(250, 0.2))

    assert plan.fallback == "no_clear_vocal_activity"
    assert plan.ranges == (selected,)
    assert not plan.gaps


@pytest.mark.parametrize("exists", [False, True])
def test_missing_or_invalid_separator_never_downloads(tmp_path, monkeypatch, exists):
    monkeypatch.chdir(tmp_path)
    if exists:
        (tmp_path / MODEL_FILENAME).write_bytes(b"invalid")
    with pytest.raises(TranscriptionError) as error:
        load_separator(tmp_path, 1)
    code = "VOCAL_MODEL_INVALID" if exists else "VOCAL_MODEL_MISSING"
    assert error.value.message.code == code


def test_prepared_stereo_preserves_channels_for_separator(tmp_path):
    source = tmp_path / "source.wav"
    prepared = tmp_path / "stereo.wav"
    values = np.tile([1000, -2000], (MODEL_PCM.sample_rate, 1)).astype(PCM_DTYPE)
    with wave.open(str(source), "wb") as audio:
        audio.setparams(
            (MODEL_PCM.channels, PCM_SAMPLE_WIDTH, MODEL_PCM.sample_rate, 0, "NONE", "")
        )
        audio.writeframes(values.tobytes())
    prepare_audio(source, prepared, 0, 10, Mock(), pcm=MODEL_PCM)
    with wave.open(str(prepared), "rb") as audio:
        assert audio.getnframes() == MODEL_PCM.sample_rate
        samples = context_window(audio, 0)

    assert samples.shape == (1, MODEL_PCM.channels, MODEL_SAMPLES)
    assert samples[0, 0].max() > 0
    assert samples[0, 1].min() < 0


def test_cli_and_web_accept_vocal_detection_for_song_mode():
    args = ["--song", "--detect-vocals", "song.wav"]
    assert parse_arguments(args).detect_vocals
    job = JobRequest.from_payload(
        {
            "operation": "transcribe",
            "options": {"song": True, "detect_vocals": True},
        }
    )
    argv = [*option_arguments(job.options, Path.cwd(), False), "song.wav"]
    assert parse_arguments(argv, parser=build_parser(parser_class=WorkerParser)).detect_vocals


def test_cli_rejects_vocal_detection_without_song_mode():
    with pytest.raises(SystemExit) as error:
        parse_arguments(["--detect-vocals", "speech.wav"])
    assert error.value.code == 2


def test_empty_guided_pass_retries_without_cutting_the_mix(monkeypatch):
    from transcriber.transcription import service
    from transcriber.transcription.inference import WindowRecognition
    from transcriber.transcription.settings import RecognitionSettings
    from transcriber.vocals.regions import VocalPlan

    selected = SampleRange(0, 6 * SAMPLE_RATE)
    gap = SampleRange(2 * SAMPLE_RATE, 4 * SAMPLE_RATE)
    plan = VocalPlan(
        (SampleRange(selected.start, gap.start), SampleRange(gap.end, selected.end)), (gap,)
    )
    attempts = []

    def recognize(_audio, _selected, _settings, _progress, metadata, *, windows=None):
        if windows is not None:
            attempts.append([window.owned for window in windows])
            metadata["inference_skipped"] = True
        else:
            assert "inference_skipped" not in metadata
            attempts.append(None)
        return WindowRecognition()

    monkeypatch.setattr(service, "recognize_windows", recognize)
    metadata = {}
    service.recognize_song(Mock(), selected, RecognitionSettings(song=True), Mock(), metadata, plan)

    assert attempts == [list(plan.ranges), None]
    assert metadata["vocal_detection"]["fallback"] == "no_lyrics_in_guided_pass"


def test_separator_can_reuse_default_weights_from_another_model_cache(tmp_path, monkeypatch):
    from transcriber.transcription.constants import DEFAULT_MODEL_CACHE

    monkeypatch.chdir(tmp_path)
    default = tmp_path / DEFAULT_MODEL_CACHE
    default.mkdir(parents=True)
    (default / MODEL_FILENAME).touch()
    selected = default / "speech-models"
    selected.mkdir()

    assert require_separator_file(selected).resolve() == default / MODEL_FILENAME

    (selected / MODEL_FILENAME).touch()
    assert require_separator_file(selected) == selected / MODEL_FILENAME
