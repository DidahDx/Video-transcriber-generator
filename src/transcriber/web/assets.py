from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from transcriber.web.constants import STATIC_CACHE_SECONDS

STATIC_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".woff2": "font/woff2",
}
STATIC_CACHE = f"private, max-age={STATIC_CACHE_SECONDS}, immutable"


@dataclass(frozen=True)
class Asset:
    content: bytes
    content_type: str


class StaticAssets:
    def __init__(self, root: Path):
        # The version covers the entire module graph, including relative imports.
        # Serve the hashed bytes for the lifetime of this process.
        assets = {}
        version = sha256()
        for path in sorted(root.iterdir()):
            if path.suffix not in STATIC_TYPES or path.is_symlink() or not path.is_file():
                continue
            content = path.read_bytes()
            assets[path.name] = Asset(content, STATIC_TYPES[path.suffix])
            version.update(path.name.encode() + b"\0" + sha256(content).digest())
        self.version = version.hexdigest()
        self._assets = assets

    def get(self, version: str, filename: str) -> Asset:
        if version != self.version or filename not in self._assets:
            raise FileNotFoundError
        return self._assets[filename]
