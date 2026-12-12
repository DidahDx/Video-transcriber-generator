import hashlib
from dataclasses import dataclass
from pathlib import Path

from transcriber.ingestion.constants import HASH_BLOCK_BYTES


@dataclass(frozen=True)
class Source:
    path: Path
    kind: str
    name: str
    location: str
    title: str | None = None
    provider: str = "local"
    source_id: str | None = None
    hls_playback_duration: float | None = None

    def metadata(self) -> dict:
        digest = hashlib.sha256()
        with self.path.open("rb") as handle:
            for block in iter(lambda: handle.read(HASH_BLOCK_BYTES), b""):
                digest.update(block)
        return {
            "type": self.kind,
            "name": self.name,
            "location": self.location,
            "title": self.title,
            "sha256": digest.hexdigest(),
            "provider": self.provider,
            "id": self.source_id or self.name,
        }
