import re
from pathlib import Path

from transcriber.web.constants import UPLOAD_BLOCK_BYTES
from transcriber.web.requests import RequestInvalid

FILE_SUFFIXES = {
    "bundle": frozenset({".manifest", ".txt", ".json", ".srt", ".vtt"}),
    "transcript": frozenset({".json"}),
    "anchors": frozenset({".json"}),
}


def save_upload(directory: Path, role: str, name: str, reader, length: int) -> Path:
    if (
        not name
        or name in {".", ".."}
        or Path(name).name != name
        or re.search(r'[\\/:*?"<>|\x00-\x1f]', name)
    ):
        raise RequestInvalid("The selected filename cannot be used. Rename the file and retry.")
    if role in FILE_SUFFIXES and Path(name).suffix.lower() not in FILE_SUFFIXES[role]:
        raise RequestInvalid("Select the file type shown next to this field.")
    directory.mkdir(exist_ok=True)
    target = directory / name
    with target.open("xb") as stream:
        try:
            remaining = length
            while remaining:
                block = reader.read(min(remaining, UPLOAD_BLOCK_BYTES))
                if not block:
                    raise RequestInvalid("The upload ended early. Select the file again.")
                stream.write(block)
                remaining -= len(block)
        except BaseException:
            stream.close()
            target.unlink(missing_ok=True)
            raise
    return target
