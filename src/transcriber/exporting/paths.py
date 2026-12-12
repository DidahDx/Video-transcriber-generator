import re
from pathlib import Path

from transcriber.diagnostics.messages import OUTPUT_CONFLICT, OUTPUT_EXISTS, OUTPUT_NAME_INVALID
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MAX_OUTPUT_NAME_LENGTH


def safe_name(name: str) -> str:
    result = re.sub(r"[^\w.\-]+", "-", name, flags=re.UNICODE).strip(".-")[:MAX_OUTPUT_NAME_LENGTH]
    if not result:
        raise TranscriptionError(OUTPUT_NAME_INVALID)
    return result


def export_paths(output_dir: Path, name: str, formats: list[str]) -> list[Path]:
    return [output_dir / f"{safe_name(name)}.{format_name}" for format_name in formats]


def validate_output_paths(paths: list[Path], overwrite: bool, source_path: Path | None = None):
    for path in paths:
        if path.is_symlink() or (source_path and path.resolve() == source_path.resolve()):
            raise TranscriptionError(OUTPUT_CONFLICT)
        if path.exists() and not overwrite:
            raise TranscriptionError(OUTPUT_EXISTS)
