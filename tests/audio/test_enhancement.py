import wave

import numpy as np

from transcriber.audio.constants import PCM_DTYPE, SAMPLE_RATE
from transcriber.audio.enhancement import filter_rumble


def test_rumble_filter_attenuates_hum_and_keeps_the_sample_timeline(tmp_path):
    seconds = np.arange(3 * SAMPLE_RATE) / SAMPLE_RATE
    mixed = (
        8_000 * np.sin(2 * np.pi * 50 * seconds) + 8_000 * np.sin(2 * np.pi * 500 * seconds)
    ).astype(PCM_DTYPE)
    samples = np.concatenate([np.zeros(SAMPLE_RATE, dtype=PCM_DTYPE), mixed])
    source = tmp_path / "prepared.wav"
    destination = tmp_path / "filtered.wav"
    with wave.open(str(source), "wb") as stream:
        stream.setparams((1, 2, SAMPLE_RATE, 0, "NONE", ""))
        stream.writeframes(samples.tobytes())
    original = source.read_bytes()

    enhancement = filter_rumble(source, destination)

    assert source.read_bytes() == original
    assert enhancement["cutoff_hz"] == 80
    assert enhancement["signal"]["duration_seconds"] == 4
    with wave.open(str(destination), "rb") as stream:
        assert stream.getnframes() == len(samples)
        output = np.frombuffer(stream.readframes(len(samples)), dtype=PCM_DTYPE)
    assert np.count_nonzero(output[:SAMPLE_RATE]) == 0
    spectrum = np.abs(np.fft.rfft(output[-SAMPLE_RATE:]))
    baseline = np.abs(np.fft.rfft(samples[-SAMPLE_RATE:]))
    assert spectrum[50] < 0.45 * baseline[50]
    assert spectrum[500] > 0.95 * baseline[500]
