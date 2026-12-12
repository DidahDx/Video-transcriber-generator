import os
import tempfile
from pathlib import Path

from transcriber.diagnostics.messages import OUTPUT_EXISTS
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import TEMP_EXPORT_SUFFIX
from transcriber.exporting.paths import export_paths, validate_output_paths
from transcriber.exporting.render import render_transcript
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def stage_export(path: Path, payload: str) -> Path:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, suffix=TEMP_EXPORT_SUFFIX, delete=False
    ) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(payload)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    return temporary


def publish_export(temporary: Path, target: Path, overwrite: bool) -> None:
    if overwrite:
        os.replace(temporary, target)
    else:
        try:
            os.link(temporary, target)
        except FileExistsError as exc:
            raise TranscriptionError(OUTPUT_EXISTS) from exc


def export_transcript(
    transcript: Transcript, output_dir: Path, name: str, formats: list[str], overwrite: bool
) -> list[Path]:
    validate_transcript(transcript)
    paths = export_paths(output_dir, name, formats)
    source_location = (
        transcript.source.get("location") if transcript.source.get("type") == "local" else None
    )
    validate_output_paths(paths, overwrite, Path(source_location) if source_location else None)
    output_dir.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for format_name, path in zip(formats, paths, strict=True):
            temporary = stage_export(path, render_transcript(transcript, format_name))
            staged.append((temporary, path))
        for temporary, target in staged:
            publish_export(temporary, target, overwrite)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
    return paths
