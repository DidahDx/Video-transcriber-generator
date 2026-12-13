import struct
import wave

from transcriber.audio import waveform
from transcriber.audio.constants import PCM_SAMPLE_WIDTH, SAMPLE_RATE


def test_waveform_preserves_absolute_peaks_and_silence(tmp_path, monkeypatch):
    monkeypatch.setattr(waveform, "WAVEFORM_BARS", 3)
    monkeypatch.setattr(waveform, "WAVEFORM_READ_FRAMES", 1)
    samples = (0, 0, 4096, -32768, 16384, 4096, -8192)
    path = tmp_path / "waveform.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(PCM_SAMPLE_WIDTH)
        audio.setframerate(SAMPLE_RATE)
        audio.writeframes(struct.pack("<7h", *samples))

    assert waveform.waveform_peaks(path) == [0.0, 1.0, 0.5]


def test_waveform_preview_tolerates_missing_audio(tmp_path):
    from transcriber.web.playback import playback_peaks

    assert playback_peaks(tmp_path / "missing.wav") == []
