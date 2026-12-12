import hashlib
import json
from pathlib import Path

from transcriber.exporting.constants import JSON_INDENT, MANIFEST_SCHEMA_VERSION
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.outcome import speech_outcome


def file_entry(format_name: str, staged: Path, target: Path) -> dict:
    with staged.open("rb") as handle:
        checksum = hashlib.file_digest(handle, "sha256").hexdigest()
    return {
        "format": format_name,
        "filename": target.name,
        "bytes": staged.stat().st_size,
        "sha256": checksum,
    }


def render_manifest(transcript: Transcript, marker: Path, entries: list[dict]) -> str:
    alignment = transcript.alignment or {}
    payload = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "complete": True,
        "output_stem": marker.stem,
        "run_id": transcript.run.get("id"),
        "generation_method": transcript.generation["method"],
        "speech_outcome": speech_outcome(transcript),
        "model_provenance": transcript.engine.get("model_provenance"),
        "vad_provenance": transcript.engine.get("vad_provenance"),
        "alignment_model": {
            "repository": alignment["model"],
            "revision": alignment["revision"],
        }
        if alignment.get("model_loaded")
        else None,
        "files": entries,
    }
    return json.dumps(payload, indent=JSON_INDENT, ensure_ascii=False) + "\n"
