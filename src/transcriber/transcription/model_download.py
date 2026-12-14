from dataclasses import dataclass
from difflib import get_close_matches
from pathlib import Path
from threading import Lock
from time import monotonic

from faster_whisper.utils import _MODELS
from huggingface_hub import constants, snapshot_download
from huggingface_hub.errors import HfHubHTTPError, LocalEntryNotFoundError
from huggingface_hub.utils import tqdm

from transcriber.diagnostics.messages import (
    EXIT_USAGE,
    MODEL_DOWNLOAD_FAILED,
    MODEL_OFFLINE,
    MODEL_STORAGE,
    ErrorMessage,
)
from transcriber.errors import TranscriptionError
from transcriber.feedback.constants import MODEL_DOWNLOAD_COMPLETE_STAGE
from transcriber.feedback.rates import format_bytes
from transcriber.transcription.constants import MODEL_FILE_PATTERNS
from transcriber.transcription.model_cache_lock import cache_mutation
from transcriber.transcription.model_capacity import DISK_RESERVE_BYTES, free_cache_bytes

TRANSFER_BAR = "huggingface_hub.snapshot_download.transfer"
FILE_BYTES_BAR = "huggingface_hub.snapshot_download"
MODEL_DOWNLOAD_STAGE = "downloading_model"
MODEL_DOWNLOAD_MESSAGE = "Downloading model weights…"
REQUIRED_CACHED_MODEL_FILES = ("config.json", "model.bin", "tokenizer.json")


class ModelDownloadProgress:
    """Bridge Hub snapshot counters to the CLI and web progress stream."""

    def __init__(self, progress, expected_bytes=None):
        self.progress = progress
        self.expected_bytes = expected_bytes
        self.lock = Lock()
        self.transfer = None
        self.files = None
        self.started = monotonic()

    def bar_class(self):
        tracker = self

        class SnapshotBar(tqdm):
            def __init__(self, *args, name=None, disable=None, **kwargs):
                super().__init__(*args, name=name, disable=True, **kwargs)
                self.tracked = name in {TRANSFER_BAR, FILE_BYTES_BAR}
                if name == TRANSFER_BAR:
                    tracker.transfer = self
                elif name == FILE_BYTES_BAR:
                    tracker.files = self

            def update(self, n=1):
                if self.tracked:
                    tracker.update(self, int(n or 0))

        return SnapshotBar

    def update(self, bar, increment):
        with self.lock:
            bar.n = max(0, bar.n + increment)
            self.emit()

    def emit(self, *, finished=False):
        if self.files is None or self.transfer is None:
            return
        ready, downloaded = self.files.n, self.transfer.n
        if ready == 0 and downloaded == 0:
            return
        total = max(ready, self.files.total or 0, self.expected_bytes or 0)
        elapsed = monotonic() - self.started
        self.progress.update(
            MODEL_DOWNLOAD_COMPLETE_STAGE if finished else MODEL_DOWNLOAD_STAGE,
            "Model download complete." if finished else MODEL_DOWNLOAD_MESSAGE,
            ready,
            total or None,
            "bytes",
            downloaded / elapsed if elapsed > 0 and downloaded > 0 else None,
            total_is_estimate=bool(total and not finished),
            transferred_bytes=downloaded,
        )


def model_repository(model: str) -> str | None:
    # Faster Whisper does not expose the Hub ID associated with an alias.
    return model if "/" in model else _MODELS.get(model)


def require_repository(model: str) -> str:
    repository = model_repository(model)
    if repository is not None:
        return repository
    suggestions = get_close_matches(model.lower(), _MODELS, n=1)
    action = (
        f"Select {suggestions[0]} as the recognition model and try again."
        if suggestions
        else "Choose a supported Whisper model or enter a compatible Hugging Face model ID."
    )
    raise TranscriptionError(
        ErrorMessage(
            "MODEL_UNKNOWN", "The speech model name is not recognized.", action, EXIT_USAGE
        )
    )


def cached_model(repository, options) -> str | None:
    try:
        snapshot = Path(snapshot_download(repository, local_files_only=True, **options))
    except LocalEntryNotFoundError:
        return None
    if all((snapshot / name).is_file() for name in REQUIRED_CACHED_MODEL_FILES):
        return str(snapshot)
    return None


@dataclass(frozen=True)
class DownloadSize:
    total_bytes: int | None
    download_bytes: int | None
    revision: str | None


def inspect_snapshot(repository, options) -> DownloadSize:
    files = snapshot_download(repository, dry_run=True, **options)
    sizes = [entry.file_size for entry in files]
    missing = [entry.file_size for entry in files if entry.will_download]
    known_missing = sum(amount or 0 for amount in missing)
    if (
        known_missing
        and free_cache_bytes(Path(options["cache_dir"])) < known_missing + DISK_RESERVE_BYTES
    ):
        raise TranscriptionError(MODEL_STORAGE)
    return DownloadSize(
        sum(sizes) if sizes and None not in sizes else None,
        known_missing if sizes and None not in missing else None,
        getattr(files[0], "commit_hash", None) if files else None,
    )


def model_download_size(cache: Path, model: str, revision: str | None = None) -> DownloadSize:
    repository = require_repository(model)
    options = {"cache_dir": cache, "revision": revision, "allow_patterns": MODEL_FILE_PATTERNS}
    try:
        cached = cached_model(repository, options)
        if cached is not None:
            snapshot = Path(cached)
            files = {path for pattern in MODEL_FILE_PATTERNS for path in snapshot.glob(pattern)}
            return DownloadSize(
                sum(path.stat().st_size for path in files if path.is_file()), 0, snapshot.name
            )
        if constants.HF_HUB_OFFLINE:
            raise TranscriptionError(MODEL_OFFLINE)
        return inspect_snapshot(repository, options)
    except (HfHubHTTPError, LocalEntryNotFoundError) as exc:
        raise TranscriptionError(MODEL_DOWNLOAD_FAILED) from exc


def download_with_progress(model, progress, patterns, *, cache_dir, revision):
    repository = require_repository(model)
    options = {"cache_dir": cache_dir, "revision": revision, "allow_patterns": patterns}
    cached = cached_model(repository, options)
    if cached is not None:
        return cached
    if constants.HF_HUB_OFFLINE:
        raise LocalEntryNotFoundError("No complete local snapshot is available.")
    directory = Path(cache_dir)
    directory.mkdir(parents=True, exist_ok=True)
    with cache_mutation(directory):
        cached = cached_model(repository, options)
        if cached is not None:
            return cached
        return fetch_snapshot(repository, options, progress)


def fetch_snapshot(repository, options, progress):
    if progress is None:
        inspect_snapshot(repository, options)
        return snapshot_download(repository, **options)
    progress.update("checking_model_storage", "Checking model download size and free space…")
    planned = inspect_snapshot(repository, options)
    if planned.download_bytes is not None:
        progress.update(
            "model_download_size", f"Model download size {format_bytes(planned.download_bytes)}."
        )
    tracker = ModelDownloadProgress(progress, planned.download_bytes)
    snapshot = snapshot_download(
        repository,
        tqdm_class=tracker.bar_class(),
        **options,
    )
    tracker.emit(finished=True)
    return snapshot
