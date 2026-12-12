import wave
from fractions import Fraction

import av
import numpy as np
import pytest

from transcriber.audio.prepare import prepare_audio
from transcriber.errors import TranscriptionError

VIDEO_WIDTH = 32
VIDEO_HEIGHT = 32
TEST_AUDIO_RATE = 16000


def create_video(path, with_audio: bool):
    with av.open(str(path), "w") as output:
        video = output.add_stream("mpeg4", rate=1)
        video.codec_context.width = VIDEO_WIDTH
        video.codec_context.height = VIDEO_HEIGHT
        video.codec_context.pix_fmt = "yuv420p"
        audio = output.add_stream("pcm_s16le", rate=TEST_AUDIO_RATE) if with_audio else None
        if audio:
            audio.codec_context.layout = "mono"
        image = np.zeros((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8)
        frame = av.VideoFrame.from_ndarray(image, format="rgb24")
        frame.pts = 0
        frame.time_base = Fraction(1, 1)
        for packet in video.encode(frame):
            output.mux(packet)
        for packet in video.encode():
            output.mux(packet)
        if audio:
            samples = np.ones((1, TEST_AUDIO_RATE), dtype=np.int16) * 1000
            frame = av.AudioFrame.from_ndarray(samples, "s16", "mono")
            frame.sample_rate = TEST_AUDIO_RATE
            frame.time_base = Fraction(1, TEST_AUDIO_RATE)
            frame.pts = TEST_AUDIO_RATE
            for packet in audio.encode(frame):
                output.mux(packet)
            for packet in audio.encode():
                output.mux(packet)


def test_real_video_delayed_audio_keeps_playback_offset(tmp_path, feedback):
    source = tmp_path / "delayed.mkv"
    create_video(source, with_audio=True)
    prepared = tmp_path / "prepared.wav"
    info = prepare_audio(source, prepared, 0, 10, feedback)
    assert info["inserted_timeline_gap_seconds"] == pytest.approx(1, abs=0.01)
    assert info["duration_seconds"] == pytest.approx(2, abs=0.01)
    with wave.open(str(prepared)) as audio:
        values = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    assert np.count_nonzero(values[:TEST_AUDIO_RATE]) == 0
    assert np.count_nonzero(values[TEST_AUDIO_RATE:]) > TEST_AUDIO_RATE // 2


def test_real_video_without_audio_has_clear_failure(tmp_path, feedback):
    source = tmp_path / "silent-video.mp4"
    create_video(source, with_audio=False)
    with pytest.raises(TranscriptionError) as caught:
        prepare_audio(source, tmp_path / "out.wav", 0, 10, feedback)
    assert caught.value.message.code == "NO_AUDIO"
