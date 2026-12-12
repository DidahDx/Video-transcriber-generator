import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from faster_whisper.utils import download_model

from transcriber.transcription.constants import MODEL_COMMIT_LENGTH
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


def resolve_model_source(settings: RecognitionSettings) -> ModelSource:
    directory = Path(settings.model)
    if directory.is_dir():
        if settings.model_revision is not None:
            raise ValueError("A Hub revision cannot be applied to a local directory.")
        return local_model_source(directory)
    snapshot = Path(
        download_model(
            settings.model, cache_dir=str(settings.model_dir), revision=settings.model_revision
        )
    )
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
