import shutil
import threading
import time
from pathlib import Path
from uuid import uuid4

from transcriber.web.constants import MAX_JOBS, SHUTDOWN_TIMEOUT_SECONDS, TERMINAL_STATES
from transcriber.web.jobs import Job
from transcriber.web.process import cancel_process
from transcriber.web.requests import JobRequest, RequestInvalid


class JobBusy(RequestInvalid):
    def __init__(self, job: Job):
        super().__init__("A local job is already running.")
        self.job = job


class JobStore:
    def __init__(self, scratch: Path, base: Path, media_root: Path, allow_private: bool):
        self.scratch, self.base, self.media_root = scratch, base, media_root
        self.allow_private = allow_private
        self.jobs = {}
        self.lock = threading.Lock()

    def create(self, request: JobRequest) -> Job:
        with self.lock:
            if len(self.jobs) >= MAX_JOBS:
                discarded = next(
                    (
                        j
                        for j in self.jobs.values()
                        if j.state in TERMINAL_STATES and j.request.operation != "transcribe"
                    ),
                    None,
                ) or next((j for j in self.jobs.values() if j.state in TERMINAL_STATES), None)
                if discarded is None:
                    raise RequestInvalid("Too many unfinished jobs. Cancel an earlier job.")
                self.jobs.pop(discarded.id)
                shutil.rmtree(discarded.directory, ignore_errors=True)
            identifier = uuid4().hex
            directory = self.scratch / identifier
            directory.mkdir()
            job = Job(request, directory, identifier)
            self.jobs[identifier] = job
            return job

    def _active_job(self) -> Job | None:
        return next((j for j in self.jobs.values() if j.state in {"running", "cancelling"}), None)

    def active_transcription(self) -> str | None:
        with self.lock:
            job = self._active_job()
            return job.id if job and job.request.operation == "transcribe" else None

    def start(self, job: Job) -> None:
        with self.lock, job.lock:
            if job.state != "ready":
                raise RequestInvalid("This job has already started or been cancelled.")
            if active := self._active_job():
                raise JobBusy(active)
            command = job.command(self.base, self.media_root, self.allow_private)
            job.state, job.started = "running", time.monotonic()
            job.thread = threading.Thread(target=job.run, args=(command, self.base), daemon=True)
            job.thread.start()

    def close(self):
        for job in self.jobs.values():
            job.cancel()
            if job.thread:
                job.thread.join(SHUTDOWN_TIMEOUT_SECONDS)
                if job.thread.is_alive() and job.process:
                    cancel_process(job.process, force=True)
                    job.thread.join(SHUTDOWN_TIMEOUT_SECONDS)
