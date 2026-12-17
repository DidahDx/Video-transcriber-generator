from pathlib import Path

from transcriber.diagnostics.messages import FILE_NOT_FOUND, SIZE_LIMIT, SOURCE_UNSUPPORTED
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import MEDIA_EXTENSIONS, PLATFORM_HOSTS
from transcriber.ingestion.direct import download_direct
from transcriber.ingestion.locations import local_path, parse_remote_url
from transcriber.ingestion.models import Source
from transcriber.ingestion.platform import download_platform
from transcriber.ingestion.settings import InputLimits


def resolve_source(
    value: str,
    workdir: Path,
    limits: InputLimits,
    progress,
    direct: bool = False,
) -> Source:
    path = local_path(value)
    if path is not None:
        if not path.is_file():
            raise TranscriptionError(FILE_NOT_FOUND)
        if path.stat().st_size > limits.max_bytes:
            raise TranscriptionError(SIZE_LIMIT)
        return Source(path, "local", path.stem, str(path))
    parsed = parse_remote_url(value)
    platform = parsed.hostname.lower() in PLATFORM_HOSTS
    if direct or (not platform and Path(parsed.path).suffix.lower() in MEDIA_EXTENSIONS):
        return download_direct(value, workdir, limits, progress, clean_links=True)
    if not platform:
        raise TranscriptionError(SOURCE_UNSUPPORTED)
    return download_platform(value, workdir, limits, progress)
