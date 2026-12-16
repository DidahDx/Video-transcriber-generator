import wave
from types import SimpleNamespace

import numpy as np
import pytest

from transcriber.audio.constants import PCM_DTYPE, SAMPLE_RATE
from transcriber.cli.parser import parse_arguments
from transcriber.errors import TranscriptionError
from transcriber.transcription.inference import recognize_window
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.service import transcribe_audio
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.windows import InferenceWindow, SampleRange, inference_windows


def write_pcm(path, samples):
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, SAMPLE_RATE, 0, "NONE", ""))
        output.writeframes(samples.astype(PCM_DTYPE).tobytes())
    return path


@pytest.fixture
def continuous_pcm(tmp_path):
    return write_pcm(tmp_path / "continuous.wav", np.full(22 * SAMPLE_RATE, 1000))


def metadata():
    return {
        "duration_seconds": 22,
        "digitally_silent": False,
        "warnings": [],
        "rms_dbfs": -30,
    }


def provider_segment(*words):
    return SimpleNamespace(
        start=words[0][1],
        end=words[-1][2],
        text="".join(text for text, _, _ in words).strip(),
        words=[
            SimpleNamespace(word=text, start=start, end=end, probability=0.9)
            for text, start, end in words
        ],
        avg_logprob=-0.1,
        no_speech_prob=0.0,
    )


@pytest.mark.parametrize("song", [False, True])
def test_only_song_profile_conditions_on_preceding_text(song):
    calls = []

    def transcribe(samples, **options):
        calls.append(options)
        return iter([]), None

    region = SampleRange(0, SAMPLE_RATE)
    recognize_window(
        SimpleNamespace(transcribe=transcribe),
        np.ones(SAMPLE_RATE),
        InferenceWindow(region, region),
        RecognitionSettings(song=song, vad=not song, hotwords="Kisumu", song_silence_guard=song),
        "en",
    )
    assert calls[0]["hallucination_silence_threshold"] == (2.0 if song else None)
    assert calls[0]["hotwords"] == "Kisumu"
    assert calls[0]["condition_on_previous_text"] is song
    assert calls[0]["vad_filter"] is not song


def stub_model(monkeypatch, windows):
    loaded, inputs = [], []

    def transcribe(samples, *, language, **options):
        count = len(inputs)
        inputs.append((len(samples) / SAMPLE_RATE, language))
        info = SimpleNamespace(
            language="en", language_probability=0.9, duration_after_vad=len(samples) / SAMPLE_RATE
        )
        return iter(windows[count]), info

    def load(settings, progress):
        loaded.append(settings)
        model = SimpleNamespace(
            model=SimpleNamespace(device="cpu", compute_type="int8"), transcribe=transcribe
        )
        return model, {}

    monkeypatch.setattr("transcriber.transcription.inference.load_model", load)
    return loaded, inputs


def test_window_cut_prefers_quiet_audio(tmp_path):
    samples = np.full(22 * SAMPLE_RATE, 1000)
    samples[round(9.0 * SAMPLE_RATE) : round(9.3 * SAMPLE_RATE)] = 0
    path = write_pcm(tmp_path / "gap.wav", samples)
    with open_prepared_audio(path) as audio:
        windows = list(inference_windows(audio, SampleRange(0, audio.getnframes()), 10))

    assert 9.0 < windows[0].owned.end / SAMPLE_RATE < 9.3
    assert windows[0].owned.end == windows[1].owned.start
    assert windows[0].context.end > windows[1].context.start
    assert all(window.context.seconds <= 14 for window in windows)
    assert windows[-1].owned.end == 22 * SAMPLE_RATE


def test_window_stitch_reuses_model_and_deduplicates_only_overlapping_word(
    continuous_pcm, monkeypatch, feedback
):
    loaded, inputs = stub_model(
        monkeypatch,
        [
            [provider_segment((" first", 1, 1.5), (" edge", 9.55, 10.15))],
            [provider_segment((" context", 0.5, 0.8), (" edge", 1.75, 2.35), (" edge", 2.8, 3.2))],
            [provider_segment((" tail", 2.3, 3.0))],
        ],
    )

    result = transcribe_audio(
        continuous_pcm, {}, metadata(), RecognitionSettings(window_seconds=10), feedback
    )

    assert len(loaded) == 1
    assert inputs == [(12, None), (14, "en"), (4, "en")]
    words = [word for segment in result.segments for word in segment.words]
    assert [word.text.strip() for word in words] == ["first", "edge", "edge", "tail"]
    assert [word.start for word in words] == pytest.approx([1, 9.55, 10.8, 20.3])
    assert result.engine["inference_window_count"] == 3
    assert result.engine["duration_after_vad_seconds"] is None


def test_clip_keeps_original_timestamps_and_duration(continuous_pcm, monkeypatch, feedback):
    _, inputs = stub_model(monkeypatch, [[provider_segment((" clip", 0.25, 0.6))]])
    result = transcribe_audio(
        continuous_pcm,
        {},
        metadata(),
        RecognitionSettings(start_seconds=11, end_seconds=13),
        feedback,
    )
    assert inputs == [(2, None)]
    assert result.segments[0].words[0].start == 11.25
    assert result.segments[0].end == pytest.approx(11.6)
    assert result.audio["duration_seconds"] == 22
    assert result.audio["transcription_range"] == {"start_seconds": 11, "end_seconds": 13}
    assert result.engine["duration_after_vad_seconds"] == 2


def test_invalid_clip_fails_before_loading_model(continuous_pcm, monkeypatch, feedback):
    loaded, _ = stub_model(monkeypatch, [])
    with pytest.raises(TranscriptionError) as error:
        transcribe_audio(
            continuous_pcm, {}, metadata(), RecognitionSettings(end_seconds=24), feedback
        )
    assert error.value.message.code == "AUDIO_RANGE_INVALID"
    assert not loaded


@pytest.mark.parametrize(
    "flags",
    [
        ["--window-seconds", "9"],
        ["--window-seconds", "121"],
        ["--start-seconds", "-1"],
        ["--start-seconds", "10", "--end-seconds", "5"],
        ["--end-seconds", "10", "--youtube-captions"],
    ],
)
def test_window_cli_rejects_invalid_ranges_or_sizes(flags):
    with pytest.raises(SystemExit) as error:
        parse_arguments(["video.mp4", *flags])
    assert error.value.code == 2


@pytest.mark.parametrize(("second_word", "expected"), [(" oh", 3), (" no", 2)])
def test_song_recovers_shared_boundary_word_without_losing_repetitions(
    continuous_pcm, monkeypatch, feedback, second_word, expected
):
    stub_model(
        monkeypatch,
        [
            [provider_segment((" Oh", 9, 9.4), (" oh", 9.8, 10.3))],
            [provider_segment((second_word, 1.7, 2.2), (" oh", 2.6, 3))],
            [],
        ],
    )
    result = transcribe_audio(
        continuous_pcm,
        {},
        metadata(),
        RecognitionSettings(window_seconds=10, song=True, vad=False),
        feedback,
    )
    words = [word for segment in result.segments for word in segment.words]
    assert len(words) == expected
    assert words[0].start == 9
    if expected == 3:
        assert (words[1].start, words[1].end) == pytest.approx((9.7, 10.2))
    assert words[-1].start == pytest.approx(10.6)
