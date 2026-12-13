from pathlib import Path

from transcriber.transcription.constants import DEFAULT_MODEL_CACHE
from transcriber.transcription.model_inventory import delete_cached_model
from transcriber.web.requests import RequestInvalid, approved_path


def cache_directory(base: Path, value: str) -> Path:
    return approved_path(value or ".", base / DEFAULT_MODEL_CACHE)


def remove_model(store, cache: Path, repository: str) -> None:
    with store.lock:
        if any(job.state in {"running", "cancelling"} for job in store.jobs.values()):
            raise RequestInvalid("Wait for the active job to finish before deleting a model.")
        delete_cached_model(cache, repository)
