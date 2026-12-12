import pytest

from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import load_model
from transcriber.transcription.settings import RecognitionSettings


def test_raw_model_failure_never_becomes_user_message(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("token=private-server-credential https://user:password@example.com")

    monkeypatch.setattr("transcriber.transcription.adapter.resolve_model_source", fail)
    with pytest.raises(TranscriptionError) as caught:
        load_model(RecognitionSettings())
    assert caught.value.message.code == "MODEL_FAILED"
    assert "private-server-credential" not in str(caught.value)
