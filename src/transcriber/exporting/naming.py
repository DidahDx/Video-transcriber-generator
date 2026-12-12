import hashlib
import re
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from transcriber.exporting.constants import (
    FALLBACK_SOURCE_NAME,
    FILENAME_FIELD_SEPARATOR,
    FILENAME_PREFIX,
    FILENAME_RUN_PREFIX,
    FILENAME_TIMESTAMP_FORMAT,
    MAX_LABEL_LENGTH,
    MAX_SOURCE_NAME_LENGTH,
    NAME_HASH_LENGTH,
    RUN_TOKEN_LENGTH,
)
from transcriber.transcripts.provenance import METHOD_AUDIO


@dataclass(frozen=True)
class RunIdentity:
    started_at: datetime
    run_id: str

    def metadata(self, output_stem: str, label: str | None) -> dict:
        return {
            "id": self.run_id,
            "started_at": self.started_at.isoformat().replace("+00:00", "Z"),
            "output_stem": output_stem,
            "label": label,
        }


def new_run() -> RunIdentity:
    return RunIdentity(datetime.now(UTC), uuid.uuid4().hex)


def filename_component(value: str, max_length: int) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", ascii_value).strip("-_")
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:NAME_HASH_LENGTH]
    if not slug:
        return f"{FALLBACK_SOURCE_NAME}-{digest}"
    if len(slug) > max_length:
        return f"{slug[: max_length - NAME_HASH_LENGTH - 1]}-{digest}"
    return slug


def output_name(
    run: RunIdentity, source: dict, label: str | None = None, method: str = METHOD_AUDIO
) -> str:
    components = [
        FILENAME_PREFIX,
        run.started_at.astimezone(UTC).strftime(FILENAME_TIMESTAMP_FORMAT),
        source["provider"],
        filename_component(source["id"], MAX_SOURCE_NAME_LENGTH),
        filename_component(method, MAX_LABEL_LENGTH),
    ]
    if label:
        components.append(filename_component(label, MAX_LABEL_LENGTH))
    components.append(FILENAME_RUN_PREFIX + run.run_id[:RUN_TOKEN_LENGTH])
    return FILENAME_FIELD_SEPARATOR.join(components)
