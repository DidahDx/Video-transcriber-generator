from pathlib import Path

import pytest

from transcriber.transcription.model_source import local_model_source, resolve_model_source
from transcriber.transcription.settings import RecognitionSettings


def test_hub_records_resolved_commit_and_passes_exact_pin(tmp_path, monkeypatch):
    revision = "a" * 40
    snapshot = tmp_path / "models--Systran--faster-whisper-small" / "snapshots" / revision

    def download(model, *, cache_dir, revision):
        assert model == "small"
        assert Path(cache_dir) == tmp_path
        assert revision == snapshot.name
        return str(snapshot)

    monkeypatch.setattr("transcriber.transcription.model_source.download_model", download)
    source = resolve_model_source(RecognitionSettings(model_dir=tmp_path, model_revision=revision))
    assert source.path == snapshot
    assert source.provenance == {
        "kind": "huggingface",
        "repository": "Systran/faster-whisper-small",
        "revision": revision,
    }


def test_requested_pin_cannot_be_replaced_with_another_snapshot(tmp_path, monkeypatch):
    snapshot = tmp_path / "models--test--speech" / "snapshots" / ("b" * 40)
    monkeypatch.setattr(
        "transcriber.transcription.model_source.download_model", lambda *a, **k: str(snapshot)
    )
    with pytest.raises(ValueError, match="requested revision"):
        resolve_model_source(RecognitionSettings(model_revision="a" * 40))


def test_local_fingerprint_does_not_depend_on_path_or_unrelated_files(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    for model in (first, second):
        model.mkdir()
        (model / "model.bin").write_bytes(b"weights")
    (second / "notes.txt").write_text("my model notes")
    initial = local_model_source(first).provenance
    assert initial["kind"] == "local"
    assert initial == local_model_source(second).provenance
    (second / "model.bin").write_bytes(b"updated weights")
    assert initial["manifest_sha256"] != local_model_source(second).provenance["manifest_sha256"]
