from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from transcriber.diagnostics.messages import OUTPUT_BUSY
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import EXPORT_LOCK_SUFFIX


@contextmanager
def lock_export(marker: Path) -> Iterator[None]:
    lock = marker.with_name(f".{marker.name}{EXPORT_LOCK_SUFFIX}")
    try:
        handle = lock.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise TranscriptionError(OUTPUT_BUSY) from exc
    try:
        handle.close()
        yield
    finally:
        lock.unlink(missing_ok=True)
