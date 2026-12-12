import wave
from fractions import Fraction

import av
import numpy as np
import pytest

from transcriber.audio.prepare import prepare_audio
from transcriber.audio.timeline import TimelineWriter
from transcriber.diagnostics.messages import DURATION_LIMIT
from transcriber.errors import TranscriptionError


def test_decoding_preserves_silence_and_duration(wav_file, tmp_path, feedback):
    destination = tmp_path / "prepared.wav"
    metadata = prepare_audio(wav_file, destination, 0, 10, feedback)
    assert metadata["duration_seconds"] == pytest.approx(3)
    assert not metadata["digitally_silent"]
    with wave.open(str(destination)) as decoded:
        samples = np.frombuffer(decoded.readframes(decoded.getnframes()), dtype="<i2")
    assert np.count_nonzero(samples[:16000]) == 0
    assert np.count_nonzero(samples[16000:32000]) > 1000
    assert np.count_nonzero(samples[32000:]) == 0


def test_corrupt_media_has_actionable_error(tmp_path, feedback):
    path = tmp_path / "fake.mp4"
    path.write_text("not media")
    with pytest.raises(TranscriptionError) as caught:
        prepare_audio(path, tmp_path / "output.wav", 0, 10, feedback)
    assert caught.value.message.code == "DECODE_FAILED"


def test_duration_and_track_limits(wav_file, tmp_path, feedback):
    with pytest.raises(TranscriptionError) as caught:
        prepare_audio(wav_file, tmp_path / "short.wav", 0, 1, feedback)
    assert caught.value.message == DURATION_LIMIT
    with pytest.raises(TranscriptionError) as caught:
        prepare_audio(wav_file, tmp_path / "track.wav", 5, 10, feedback)
    assert caught.value.message.code == "TRACK_MISSING"


def test_timeline_inserts_delayed_audio_and_rejects_backward_jump(tmp_path):
    with wave.open(str(tmp_path / "offset.wav"), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        writer = TimelineWriter(output, origin=0, max_duration=10)
        frame = av.AudioFrame.from_ndarray(np.ones((1, 16000), dtype=np.int16), "s16", "mono")
        frame.sample_rate = 16000
        frame.time_base = Fraction(1, 16000)
        frame.pts = 32000
        writer.consume(frame)
        assert writer.gap_samples == 32000
        assert writer.statistics.samples == 48000
        frame.pts = 0
        with pytest.raises(TranscriptionError) as caught:
            writer.consume(frame)
        assert caught.value.message.code == "TIMELINE_BROKEN"


@pytest.mark.parametrize(("advertised_duration", "should_match"), [(6, True), (12, False)])
def test_twitch_hls_clock_resets_preserve_gap_and_verify_duration(
    tmp_path, advertised_duration, should_match
):
    with wave.open(str(tmp_path / "twitch-hls.wav"), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        writer = TimelineWriter(output, 100, 30, hls_playback_duration=advertised_duration)
        frame = av.AudioFrame.from_ndarray(np.ones((1, 16000), dtype=np.int16), "s16", "mono")
        frame.sample_rate = 16000
        frame.time_base = Fraction(1, 16000)
        for seconds in (100, 41, 42, 103, 105):
            frame.pts = seconds * frame.sample_rate
            writer.consume(frame)

        assert writer.clock_resets == 2
        assert writer.gap_samples == 16000
        assert writer.statistics.samples == 6 * 16000
        if should_match:
            writer.validate_hls_duration()
        else:
            with pytest.raises(TranscriptionError) as caught:
                writer.validate_hls_duration()
            assert caught.value.message.code == "TIMELINE_BROKEN"
