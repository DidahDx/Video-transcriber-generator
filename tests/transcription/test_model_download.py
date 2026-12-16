from types import SimpleNamespace

import pytest
from huggingface_hub.errors import LocalEntryNotFoundError

from transcriber.errors import TranscriptionError
from transcriber.transcription import model_download


def test_model_progress_distinguishes_network_and_file_bytes(monkeypatch):
    events = []
    tracker = model_download.ModelDownloadProgress(
        SimpleNamespace(update=lambda *a, **k: events.append((a, k)))
    )
    monkeypatch.setattr(model_download, "monotonic", lambda: tracker.started + 2)
    bar = tracker.bar_class()
    transfers = bar(name=model_download.TRANSFER_BAR, total=1000)
    files = bar(name=model_download.FILE_BYTES_BAR, total=1000)
    files.update(1000)
    transfers.update(800)
    tracker.emit(finished=True)
    event, metadata = events[-1]
    assert event[0] == "model_downloaded"
    assert event[2:] == (1000, 1000, "bytes", 400)
    assert metadata == {"total_is_estimate": False, "transferred_bytes": 800}


def test_model_download_checks_free_space_before_fetching(tmp_path, monkeypatch):
    monkeypatch.setattr(model_download.constants, "HF_HUB_OFFLINE", False)
    monkeypatch.setattr(model_download, "free_cache_bytes", lambda cache: 0)

    def inspect_size(*args, local_files_only=False, dry_run=False, **kwargs):
        if local_files_only:
            raise LocalEntryNotFoundError("No cache")
        assert dry_run
        return [SimpleNamespace(file_size=1000, will_download=True)]

    monkeypatch.setattr(model_download, "snapshot_download", inspect_size)
    progress = SimpleNamespace(update=lambda *a, **k: None)
    with pytest.raises(TranscriptionError) as exc:
        model_download.download_with_progress(
            "tiny", progress, ("model.bin",), cache_dir=tmp_path, revision=None
        )
    assert exc.value.message.code == "MODEL_STORAGE"


def test_download_once_then_use_the_same_snapshot_offline(tmp_path, monkeypatch):
    monkeypatch.setattr(model_download.constants, "HF_HUB_OFFLINE", False)
    calls = []
    complete = ("config.json", "model.bin", "tokenizer.json")

    def snapshot(repository, *, local_files_only=False, dry_run=False, **kwargs):
        if local_files_only:
            calls.append("cache")
            if not (tmp_path / "model.bin").exists():
                raise LocalEntryNotFoundError("No cache")
        elif dry_run:
            calls.append("size")
            return [SimpleNamespace(file_size=32, will_download=True)]
        else:
            calls.append("download")
            for filename in complete:
                (tmp_path / filename).write_bytes(b"model")
        return str(tmp_path)

    monkeypatch.setattr(model_download, "snapshot_download", snapshot)
    monkeypatch.setattr(model_download, "free_cache_bytes", lambda cache: 1024**3)
    options = {"cache_dir": tmp_path, "revision": "a" * 40}
    downloaded = model_download.download_with_progress("tiny", None, complete, **options)
    cached_online = model_download.download_with_progress("tiny", None, complete, **options)
    monkeypatch.setattr(model_download.constants, "HF_HUB_OFFLINE", True)
    cached_offline = model_download.download_with_progress("tiny", None, complete, **options)

    assert downloaded == cached_online == cached_offline
    assert calls == ["cache", "cache", "size", "download", "cache", "cache"]


def test_misspelled_model_suggests_supported_name():
    with pytest.raises(TranscriptionError) as exc:
        model_download.require_repository("large-tubro-3")
    assert exc.value.message.code == "MODEL_UNKNOWN"
    assert "large-v3-turbo" in exc.value.message.action
    assert model_download.require_repository("turbo") == model_download.require_repository(
        "large-v3-turbo"
    )


def test_size_preflight_counts_only_missing_files_and_pins_the_revision(tmp_path, monkeypatch):
    monkeypatch.setattr(model_download.constants, "HF_HUB_OFFLINE", False)
    monkeypatch.setattr(model_download, "free_cache_bytes", lambda _cache: 1024**3)
    revision = "b" * 40

    def snapshot(repository, *, local_files_only=False, dry_run=False, **kwargs):
        assert repository == "Systran/faster-whisper-small"
        assert kwargs["revision"] == revision
        if local_files_only:
            raise LocalEntryNotFoundError("Incomplete cache")
        assert dry_run
        return [
            SimpleNamespace(file_size=128, will_download=False, commit_hash=revision),
            SimpleNamespace(file_size=768, will_download=True, commit_hash=revision),
        ]

    monkeypatch.setattr(model_download, "snapshot_download", snapshot)

    plan = model_download.model_download_size(tmp_path, "small", revision)

    assert plan == model_download.DownloadSize(896, 768, revision)


def test_inventory_orders_complete_revisions_and_skips_partial_files(tmp_path):
    import os

    from transcriber.transcription.model_inventory import cached_models

    snapshots = tmp_path / "models--Systran--faster-whisper-small" / "snapshots"
    for key, modified in [("a", 200), ("b", 100), ("c", 300)]:
        snapshot = snapshots / (key * 40)
        snapshot.mkdir(parents=True)
        for name in model_download.REQUIRED_CACHED_MODEL_FILES:
            path = snapshot / name
            path.write_bytes(b"fixture")
            os.utime(path, (modified, modified))
            if key == "c":
                break

    [entry] = cached_models(tmp_path)
    assert entry["revision"] == "a" * 40
    assert entry["revisions"] == ["a" * 40, "b" * 40]
