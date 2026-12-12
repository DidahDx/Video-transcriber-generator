import os
import tempfile
from pathlib import Path

from transcriber.diagnostics.messages import OUTPUT_EXISTS
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MANIFEST_EXTENSION, TEMP_EXPORT_SUFFIX
from transcriber.exporting.cues import subtitle_cues
from transcriber.exporting.lock import lock_export
from transcriber.exporting.manifest import file_entry, render_manifest
from transcriber.exporting.paths import export_paths, validate_output_paths
from transcriber.exporting.readability import subtitle_quality
from transcriber.exporting.render import render_transcript
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def stage_export(path: Path, payload: str) -> Path:
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.stem}.",
        suffix=TEMP_EXPORT_SUFFIX,
        delete=False,
    )
    temporary = Path(handle.name)
    try:
        with handle:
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


def publish_bundle(
    transcript: Transcript, outputs: list[tuple[str, Path]], marker: Path, overwrite: bool
) -> None:
    cues = subtitle_cues(transcript)
    transcript.subtitle_quality = subtitle_quality(cues)
    transcript.run["manifest_filename"] = marker.name
    staged = []
    entries = []
    try:
        for format_name, path in outputs:
            temporary = stage_export(path, render_transcript(transcript, format_name, cues=cues))
            staged.append((temporary, path))
            entries.append(file_entry(format_name, temporary, path))
        receipt = stage_export(marker, render_manifest(transcript, marker, entries))
        staged.append((receipt, marker))
        if overwrite:
            marker.unlink(missing_ok=True)
        for temporary, target in staged:
            publish_export(temporary, target, overwrite)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


def export_transcript(
    transcript: Transcript, output_dir: Path, name: str, formats: list[str], overwrite: bool
) -> list[Path]:
    validate_transcript(transcript)
    *paths, marker = export_paths(output_dir, name, [*formats, MANIFEST_EXTENSION])
    source_location = (
        transcript.source.get("location") if transcript.source.get("type") == "local" else None
    )
    source_path = Path(source_location) if source_location else None
    output_dir.mkdir(parents=True, exist_ok=True)
    with lock_export(marker):
        validate_output_paths([*paths, marker], overwrite, source_path)
        publish_bundle(transcript, list(zip(formats, paths, strict=True)), marker, overwrite)
    return paths
