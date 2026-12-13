from pathlib import Path

from huggingface_hub.utils import WeakFileLock

CACHE_MUTATION_LOCK = ".transcriber-cache.lock"


def cache_mutation(cache: Path):
    return WeakFileLock(cache.resolve() / CACHE_MUTATION_LOCK)
