import os
import shutil
from pathlib import Path

from transcriber.feedback.constants import BYTES_PER_GIB, BYTES_PER_MIB

MODEL_SIZES_MIB = {
    "tiny": 75,
    "base": 145,
    "small": 464,
    "medium": 1465,
    "large-v3-turbo": 1545,
    "large-v3": 2950,
}
DISK_RESERVE_BYTES = 128 * BYTES_PER_MIB
RAM_RESERVE_BYTES = 2 * BYTES_PER_GIB


def estimated_model_bytes(model: str) -> int | None:
    amount = MODEL_SIZES_MIB.get(model.removesuffix(".en"))
    return amount * BYTES_PER_MIB if amount is not None else None


def free_cache_bytes(cache: Path) -> int:
    while not cache.exists() and cache != cache.parent:
        cache = cache.parent
    return shutil.disk_usage(cache).free


def physical_memory_bytes() -> int | None:
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        return None
    return pages * page_size if pages > 0 and page_size > 0 else None


def cuda_is_available() -> bool:
    from ctranslate2 import get_cuda_device_count

    try:
        return get_cuda_device_count() > 0
    except RuntimeError:
        return False
