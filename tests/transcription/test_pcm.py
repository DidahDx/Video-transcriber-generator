from types import SimpleNamespace

import numpy as np

from transcriber.transcription.pcm import load_prepared_samples
from transcriber.transcription.service import transcribe_audio
from transcriber.transcription.settings import RecognitionSettings


def test_prepared_pcm_samples_keep_silence(wav_file):
    samples = load_prepared_samples(wav_file)
    assert samples.dtype == np.float32
    assert samples.shape == (48000,)
    assert np.count_nonzero(samples[:16000]) == 0
    assert np.max(np.abs(samples)) < 1


def test_recognizer_receives_pcm_array_not_provider_file_decoder(monkeypatch, wav_file, feedback):
    received = []

    def transcribe(samples, **options):
        received.append(samples)
        return iter([]), SimpleNamespace(language="en", language_probability=1)

    model = SimpleNamespace(
        model=SimpleNamespace(device="cpu", compute_type="int8"),
        transcribe=transcribe,
    )
    monkeypatch.setattr("transcriber.transcription.service.load_model", lambda settings: model)
    audio = {"duration_seconds": 3, "digitally_silent": False, "warnings": [], "rms_dbfs": -20}
    result = transcribe_audio(wav_file, {}, audio, RecognitionSettings(language="en"), feedback)
    assert isinstance(received[0], np.ndarray)
    assert received[0].dtype == np.float32
    assert result.engine["forced_alignment"] is False
    assert result.warnings
