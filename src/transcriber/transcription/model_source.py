import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from huggingface_hub import constants as hub_constants
from huggingface_hub.errors import HfHubHTTPError, LocalEntryNotFoundError

from transcriber.diagnostics.messages import MODEL_DOWNLOAD_FAILED, MODEL_FAILED, MODEL_OFFLINE
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import MODEL_COMMIT_LENGTH
from transcriber.transcription.model_download import download_with_progress
from transcriber.transcription.settings import RecognitionSettings

COMMIT_PATTERN = re.compile(rf"[a-fA-F0-9]{{{MODEL_COMMIT_LENGTH}}}")
MODEL_FILES = ("config.json", "model.bin", "tokenizer.json", "preprocessor_config.json")
VOCABULARY_PATTERN = "vocabulary.*"
CACHE_REPO_PREFIX = "models--"


@dataclass(frozen=True)
class ModelSource:
    path: Path
    provenance: dict


def local_model_source(directory: Path) -> ModelSource:
    paths = {directory / filename for filename in MODEL_FILES}
    paths.update(directory.glob(VOCABULARY_PATTERN))
    files = []
    for path in sorted(paths):
        if path.is_file():
            with path.open("rb") as handle:
                files.append(
                    {"name": path.name, "sha256": hashlib.file_digest(handle, "sha256").hexdigest()}
                )
    manifest = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return ModelSource(
        directory,
        {"kind": "local", "files": files, "manifest_sha256": hashlib.sha256(manifest).hexdigest()},
    )


def resolve_model_source(settings: RecognitionSettings, progress=None) -> ModelSource:
    directory = Path(settings.model)
    if directory.is_dir():
        if settings.model_revision is not None:
            raise ValueError("A Hub revision cannot be applied to a local directory.")
        return local_model_source(directory)
    options = {"cache_dir": str(settings.model_dir), "revision": settings.model_revision}
    try:
        snapshot = Path(
            download_with_progress(
                settings.model, progress, (*MODEL_FILES, VOCABULARY_PATTERN), **options
            )
        )
    except LocalEntryNotFoundError as exc:
        message = MODEL_OFFLINE if hub_constants.HF_HUB_OFFLINE else MODEL_DOWNLOAD_FAILED
        raise TranscriptionError(message) from exc
    except HfHubHTTPError as exc:
        raise TranscriptionError(MODEL_DOWNLOAD_FAILED) from exc
    if settings.model_revision is not None and snapshot.name != settings.model_revision:
        raise ValueError("The resolved snapshot does not match the requested revision.")
    repository = snapshot.parent.parent.name
    if (
        snapshot.parent.name != "snapshots"
        or not repository.startswith(CACHE_REPO_PREFIX)
        or not COMMIT_PATTERN.fullmatch(snapshot.name)
    ):
        raise ValueError("The model download did not resolve to a versioned snapshot.")
    return ModelSource(
        snapshot,
        {
            "kind": "huggingface",
            "repository": repository.removeprefix(CACHE_REPO_PREFIX).replace("--", "/"),
            "revision": snapshot.name,
        },
    )


def prefetch_model(settings: RecognitionSettings, progress) -> ModelSource:
    progress.update("loading_model", "Checking the selected speech model…")
    try:
        return resolve_model_source(settings, progress)
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(MODEL_FAILED) from exc
