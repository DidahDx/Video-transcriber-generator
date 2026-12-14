from pathlib import Path

from transcriber.alignment.constants import MAX_TEXT_BYTES
from transcriber.ingestion.constants import DEFAULT_MAX_INPUT_MIB, MIB

HOST = "127.0.0.1"
DEFAULT_PORT = 8765
ASSETS = Path(__file__).with_name("static")
DEFAULT_MEDIA_ROOT = Path("imports")
DEFAULT_WEB_WORK_ROOT = Path(".cache/web-work")
MAX_UPLOAD_BYTES = DEFAULT_MAX_INPUT_MIB * MIB
MAX_REFERENCE_BYTES = MAX_TEXT_BYTES
MAX_METADATA_BYTES = 64 * MIB
MAX_REQUEST_BYTES = MAX_TEXT_BYTES
UPLOAD_BLOCK_BYTES = MIB
SOCKET_TIMEOUT_SECONDS = 30
REQUEST_QUEUE_SIZE = 32
STATIC_CACHE_SECONDS = 31_536_000
SHUTDOWN_TIMEOUT_SECONDS = 10
MAX_JOBS = 24
MAX_EVENTS = 32
PROGRESS_UPDATE_SECONDS = 0.5
MAX_WARNINGS = 64
MAX_UPLOAD_FILES = 5
TOKEN_HEADER = "X-Transcriber-Token"
API = "/api"
OPERATIONS = ("transcribe", "verify", "reexport", "download-model")
TERMINAL_STATES = frozenset({"completed", "failed", "cancelled"})
FILE_ROLES = {
    "transcribe": {
        "media": MAX_UPLOAD_BYTES,
        "reference": MAX_REFERENCE_BYTES,
        "anchors": MAX_REFERENCE_BYTES,
    },
    "reexport": {"transcript": MAX_METADATA_BYTES},
    "verify": {"bundle": MAX_METADATA_BYTES},
    "download-model": {},
}
PREVIEW_FILENAME = "preview.json"
PLAYBACK_FILENAME = "playback.wav"
MAX_PLAYBACK_BYTES = 512 * MIB
RESULT_FILENAME = "result.json"
