import json
import shutil
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from transcriber.ingestion.locations import safe_url
from transcriber.web.constants import (
    MAX_EVENTS,
    MAX_UPLOAD_FILES,
    MAX_WARNINGS,
    PLAYBACK_FILENAME,
    PREVIEW_FILENAME,
)
from transcriber.web.process import cancel_process, capture_result
from transcriber.web.requests import JobRequest, RequestInvalid, option_arguments, select_media

MISSING_INPUT = "Choose the required input files before starting."


@dataclass
class Job:
    request: JobRequest
    directory: Path
    id: str
    state: str = "ready"
    started: float | None = None
    stopped: float | None = None
    uploads: dict = field(default_factory=dict)
    files: dict = field(default_factory=dict)
    result: dict | None = None
    error: dict | None = None
    events: deque = field(default_factory=lambda: deque(maxlen=MAX_EVENTS))
    warnings: deque = field(default_factory=lambda: deque(maxlen=MAX_WARNINGS))
    lock: threading.RLock = field(default_factory=threading.RLock)
    process: subprocess.Popen | None = None
    approval_url: str | None = None
    thread: threading.Thread | None = None

    @property
    def preview(self) -> Path:
        return self.directory / PREVIEW_FILENAME

    @property
    def playback(self) -> Path:
        return self.directory / PLAYBACK_FILENAME

    def summary(self) -> dict:
        with self.lock:
            source = self.uploads.get("media")
            if self.request.mode == "link":
                label = safe_url(self.request.source)
            else:
                label = source.name if source else Path(unquote(self.request.source)).name
            elapsed = (
                0 if self.started is None else (self.stopped or time.monotonic()) - self.started
            )
            return {
                "id": self.id,
                "state": self.state,
                "approval_url": self.approval_url if self.state == "running" else None,
                "source": label,
                "operation": self.request.operation,
                "progress_mode": (
                    "none"
                    if self.request.options.get("quiet")
                    else self.request.options.get("progress", "auto")
                ),
                "elapsed_seconds": round(elapsed, 1),
                "events": list(self.events),
                "warnings": list(self.warnings),
                "error": self.error,
                "result": self.result,
                "has_transcript": self.state == "completed" and self.preview.is_file(),
                "has_playback": self.state == "completed" and self.playback.is_file(),
            }

    def command(self, base: Path, media_root: Path, allow_private: bool) -> list[str]:
        args = [
            sys.executable,
            "-m",
            "transcriber.web.worker",
            self.request.operation,
            str(self.preview),
        ]
        options = option_arguments(self.request.options, base, allow_private)
        if self.request.operation == "download-model":
            return [*args, *options]
        if self.request.operation == "verify":
            manifests = list((self.directory / "bundle").glob("*.manifest"))
            if len(manifests) != 1:
                raise RequestInvalid("Choose one manifest and all of its matching export files.")
            return [*args, str(manifests[0]), *options]
        if self.request.operation == "reexport":
            if "transcript" not in self.uploads:
                raise RequestInvalid(MISSING_INPUT)
            return [*args, str(self.uploads["transcript"]), *options]

        if self.request.mode == "link":
            source = self.request.source
        elif self.request.mode == "path":
            source = str(select_media(self.request.source, media_root))
        else:
            if "media" not in self.uploads:
                raise RequestInvalid(MISSING_INPUT)
            source = str(self.uploads["media"])
        if not self.request.options.get("work_dir"):
            options.append(f"--work-dir={self.directory / 'work'}")
        for role, flag in (("reference", "align-text"), ("anchors", "alignment-anchors")):
            if role in self.uploads:
                options.append(f"--{flag}={self.uploads[role]}")
        return [*args, *options, "--", source]

    def put_upload(self, role: str, name: str, reader, length: int):
        from transcriber.web.uploads import save_upload

        with self.lock:
            if self.state != "ready":
                raise RequestInvalid("Uploads are available before a job starts.")
            if role == "bundle":
                if len(self.uploads) >= MAX_UPLOAD_FILES:
                    raise RequestInvalid("Choose at most one manifest and four export files.")
                key = f"bundle/{name}"
            else:
                key = role
            if key in self.uploads:
                raise RequestInvalid("This file was already added to the job.")
            self.uploads[key] = save_upload(self.directory / role, role, name, reader, length)

    def cancel(self):
        with self.lock:
            if self.state == "ready":
                self.state = "cancelled"
                self.discard_uploads()
            elif self.state == "running":
                self.state = "cancelling"
                if self.process:
                    cancel_process(self.process)

    def discard_uploads(self):
        # Keep upload names for the job summary, while removing the actual media bytes.
        for folder in {path.parent for path in self.uploads.values()}:
            shutil.rmtree(folder, ignore_errors=True)

    def read_event(self, line: str):
        try:
            event = json.loads(line)
        except ValueError:
            return
        if not isinstance(event, dict):
            return
        with self.lock:
            match event.get("type"):
                case "approval":
                    self.approval_url = event.get("url")
                case "progress":
                    if event.get("stage") != "approval":
                        self.approval_url = None
                    self.events.append(event)
                case "warning":
                    self.warnings.append(event["message"])
                case "error":
                    self.error = event

    def run(self, command: list[str], base: Path):
        status, result = capture_result(self, command, base)
        with self.lock:
            if status == 0 and result is not None:
                files = [Path(filename) for filename in result.pop("files", [])]
                self.files = {path.name: path for path in files}
                self.warnings.extend(result.pop("warnings", []))
                self.result = result
                self.state = "completed"
            elif self.state == "cancelling" or status == 130:
                self.state = "cancelled"
            else:
                self.state = "failed"
                self.error = self.error or {
                    "code": "WEB_WORKER_FAILED",
                    "message": "The local worker did not finish.",
                    "action": "Check the source or settings and start a new job.",
                }
            self.process = None
            self.approval_url = None
            self.stopped = time.monotonic()
            self.discard_uploads()
