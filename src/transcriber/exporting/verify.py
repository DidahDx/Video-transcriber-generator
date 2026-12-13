import json
from pathlib import Path

from transcriber.diagnostics.messages import BUNDLE_INVALID, BUNDLE_VERSION_UNSUPPORTED
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import FORMATS, MANIFEST_EXTENSION, MANIFEST_SCHEMA_VERSION
from transcriber.exporting.manifest import file_entry


def verify_bundle(path: Path, expected: list[str] | None = None) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload["schema_version"] != MANIFEST_SCHEMA_VERSION:
            raise TranscriptionError(BUNDLE_VERSION_UNSUPPORTED)
        if (
            path.suffix != f".{MANIFEST_EXTENSION}"
            or payload["complete"] is not True
            or payload["output_stem"] != path.stem
            or not isinstance(payload["files"], list)
            or not payload["files"]
        ):
            raise ValueError
        seen = set()
        for entry in payload["files"]:
            fmt = entry["format"]
            if fmt not in FORMATS or fmt in seen:
                raise ValueError
            target = path.with_suffix(f".{fmt}")
            if (
                entry["filename"] != target.name
                or not target.is_file()
                or target.is_symlink()
                or type(entry["bytes"]) is not int
                or file_entry(fmt, target, target) != entry
            ):
                raise ValueError
            seen.add(fmt)
        if expected is not None and set(expected) != seen:
            raise ValueError
    except (KeyError, OSError, TypeError, ValueError) as error:
        raise TranscriptionError(BUNDLE_INVALID) from error
    return payload
