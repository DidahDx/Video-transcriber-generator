from dataclasses import replace
from pathlib import Path

from faster_whisper.utils import available_models
from huggingface_hub import scan_cache_dir

from transcriber.diagnostics.messages import MODEL_CACHE_MISSING, MODEL_CACHE_UNSAFE
from transcriber.errors import TranscriptionError
from transcriber.transcription.model_cache_lock import cache_mutation
from transcriber.transcription.model_capacity import (
    DISK_RESERVE_BYTES,
    RAM_RESERVE_BYTES,
    cuda_is_available,
    estimated_model_bytes,
    free_cache_bytes,
    physical_memory_bytes,
)
from transcriber.transcription.model_download import (
    REQUIRED_CACHED_MODEL_FILES,
    model_repository,
    require_repository,
)

SUGGESTED_MODELS = (
    "tiny",
    "tiny.en",
    "base",
    "base.en",
    "small",
    "small.en",
    "medium",
    "medium.en",
    "large-v3-turbo",
    "large-v3",
    "distil-large-v3.5",
)


def available_model_names() -> tuple[str, ...]:
    supported = available_models()
    return tuple(
        name for name in dict.fromkeys((*SUGGESTED_MODELS, *supported)) if name in supported
    )


def scan_models(cache: Path):
    return scan_cache_dir(cache) if cache.is_dir() else None


def cached_models(cache: Path) -> list[dict]:
    info = scan_models(cache)
    if info is None:
        return []
    models = []
    names = available_model_names()
    for repo in sorted(info.repos, key=lambda item: item.repo_id.lower()):
        if repo.repo_type != "model":
            continue
        revisions = sorted(
            (item for item in repo.revisions if has_weights(item)),
            key=lambda item: (item.last_modified, item.commit_hash),
            reverse=True,
        )
        if not revisions:
            continue
        alias = next(
            (name for name in names if model_repository(name) == repo.repo_id), repo.repo_id
        )
        models.append(
            {
                "name": alias,
                "repository": repo.repo_id,
                "size": repo.size_on_disk,
                "revision": revisions[0].commit_hash,
                "revisions": [item.commit_hash for item in revisions],
            }
        )
    return models


def has_weights(revision) -> bool:
    filenames = {file.file_name for file in revision.files}
    return all(name in filenames for name in REQUIRED_CACHED_MODEL_FILES)


def assess_model(cache: Path, name: str, device: str) -> dict:
    size = estimated_model_bytes(name)
    free = free_cache_bytes(cache)
    memory = physical_memory_bytes()
    repository = model_repository(name)
    cached = any(item["repository"] == repository for item in cached_models(cache))
    return {
        "estimated_size": size,
        "free_bytes": free,
        "memory_bytes": memory,
        "cached": cached,
        "disk_ok": None if size is None else cached or free >= size + DISK_RESERVE_BYTES,
        "memory_ok": None
        if size is None or memory is None or device == "cuda"
        else memory >= RAM_RESERVE_BYTES + 2 * size,
        "cuda_available": cuda_is_available() if device == "cuda" else None,
    }


def delete_cached_model(cache: Path, name: str) -> str:
    cache = cache.resolve()
    repository = require_repository(name)
    if not cache.is_dir():
        raise TranscriptionError(MODEL_CACHE_MISSING)
    with cache_mutation(cache):
        info = scan_models(cache)
        repo = (
            next(
                (
                    item
                    for item in info.repos
                    if item.repo_type == "model"
                    and item.repo_id == repository
                    and any(has_weights(revision) for revision in item.revisions)
                ),
                None,
            )
            if info is not None
            else None
        )
        if repo is None:
            raise TranscriptionError(MODEL_CACHE_MISSING)
        strategy = replace(info, repos=frozenset({repo})).delete_revisions(
            *(revision.commit_hash for revision in repo.revisions)
        )
        paths = strategy.blobs | strategy.refs | strategy.repos | strategy.snapshots
        if any(
            path.resolve() == cache or not path.resolve().is_relative_to(cache) for path in paths
        ):
            raise TranscriptionError(MODEL_CACHE_UNSAFE)
        strategy.execute()
        if repo.repo_path.exists():
            raise OSError("Model cache removal did not complete.")
        return repository
