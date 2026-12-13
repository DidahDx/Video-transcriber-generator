from __future__ import annotations

import os
import re
import shutil
import wave
from contextlib import suppress
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING

from transcriber.audio.waveform import waveform_peaks
from transcriber.web.constants import MAX_PLAYBACK_BYTES, UPLOAD_BLOCK_BYTES

if TYPE_CHECKING:
    from transcriber.web.server import Handler

BYTE_RANGE = re.compile(r"bytes=([0-9]{0,19})-([0-9]{0,19})", re.ASCII)
PLAYBACK_TYPE = "audio/wav"


def retain_playback(source: Path, target: Path) -> None:
    """Keep the analyzed timeline in the job scratch directory for playback."""
    temporary = target.with_suffix(".tmp")
    try:
        if source.stat().st_size <= MAX_PLAYBACK_BYTES:
            shutil.move(source, temporary)
            temporary.replace(target)
    except OSError:
        with suppress(OSError):
            temporary.unlink(missing_ok=True)


def playback_peaks(path: Path) -> list[float]:
    with suppress(OSError, EOFError, ValueError, wave.Error):
        return waveform_peaks(path)
    return []


def requested_range(value: str, size: int) -> tuple[int, int] | None:
    match = BYTE_RANGE.fullmatch(value.strip())
    if match is None or size == 0:
        return None
    first, last = match.groups()
    if not first:
        count = int(last or "0")
        return (max(0, size - count), size - 1) if count else None
    start = int(first)
    end = min(size - 1, int(last)) if last else size - 1
    return (start, end) if start <= end else None


def send_playback(handler: Handler, path: Path) -> None:
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        value = handler.headers.get("Range")
        bounds = requested_range(value, size) if value is not None else (0, size - 1)
        if bounds is None:
            handler.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            handler.send_header("Content-Range", f"bytes */{size}")
            handler.headers_for(PLAYBACK_TYPE, 0)
            return
        start, end = bounds
        handler.send_response(HTTPStatus.PARTIAL_CONTENT if value else HTTPStatus.OK)
        handler.send_header("Accept-Ranges", "bytes")
        if value:
            handler.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        remaining = end - start + 1
        handler.headers_for(PLAYBACK_TYPE, remaining)
        stream.seek(start)
        while remaining and (block := stream.read(min(remaining, UPLOAD_BLOCK_BYTES))):
            handler.wfile.write(block)
            remaining -= len(block)
