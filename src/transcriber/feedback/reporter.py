import json
import sys
import threading
import time
from dataclasses import replace

from transcriber.feedback.constants import (
    HEARTBEAT_INTERVAL_SECONDS,
    MESSAGE_STAGE,
    PERCENT_SCALE,
    PLAIN_UPDATE_INTERVAL_SECONDS,
)
from transcriber.feedback.events import ProgressEvent
from transcriber.feedback.rates import format_download_amount, format_download_rate, measured_rate
from transcriber.feedback.terminal import TerminalProgress


class ProgressReporter:
    def __init__(self, mode: str, stream=None, *, update_interval=PLAIN_UPDATE_INTERVAL_SECONDS):
        self.stream = stream if stream is not None else sys.stderr
        self.mode = ("terminal" if self.stream.isatty() else "plain") if mode == "auto" else mode
        self.terminal = TerminalProgress(self.stream) if self.mode == "terminal" else None
        self.started = time.monotonic()
        self.last_emitted = self.started
        self.current = None
        self.update_interval = update_interval
        self.lock = threading.RLock()
        self.stopped = threading.Event()
        self.heartbeat = None

    def __enter__(self):
        if self.terminal:
            self.terminal.start()
        if self.mode in ("plain", "json"):
            self.heartbeat = threading.Thread(target=self._heartbeat, daemon=True)
            self.heartbeat.start()
        return self

    def __exit__(self, *exception):
        self.stopped.set()
        if self.heartbeat:
            self.heartbeat.join()
        if self.terminal:
            self.terminal.stop()

    def __call__(self, message: str):
        self.update(MESSAGE_STAGE, message)

    def update(
        self,
        stage,
        message,
        completed=None,
        total=None,
        unit=None,
        rate_per_second=None,
        total_is_estimate=False,
        transferred_bytes=None,
    ):
        event = ProgressEvent(
            stage,
            message,
            completed,
            total,
            unit,
            measured_rate(rate_per_second),
            total_is_estimate,
            transferred_bytes,
        )
        with self.lock:
            changed = (
                self.current is None
                or self.current.stage != stage
                or self.current.message != message
            )
            self.current = event
            now = time.monotonic()
            if self.terminal or changed or now - self.last_emitted >= self.update_interval:
                self._emit(event, now)

    def _emit(self, event: ProgressEvent, now: float):
        self.last_emitted = now
        if self.mode == "none":
            return
        if self.terminal and not self.stopped.is_set():
            self.terminal.show(event)
        elif self.mode == "json":
            print(json.dumps(event.to_dict(now - self.started)), file=self.stream, flush=True)
        else:
            fraction = ""
            if event.total and event.completed is not None:
                fraction = f" {event.completed / event.total * PERCENT_SCALE:.0f}%"
            speed = format_download_rate(event.rate_per_second, event.unit)
            amount = format_download_amount(event)
            detail = "".join(f" | {value}" for value in (amount, speed) if value)
            print(
                f"[{now - self.started:.1f}s] {event.message}{fraction}{detail}",
                file=self.stream,
                flush=True,
            )

    def _heartbeat(self):
        while not self.stopped.wait(HEARTBEAT_INTERVAL_SECONDS):
            with self.lock:
                now = time.monotonic()
                if self.current and now - self.last_emitted >= HEARTBEAT_INTERVAL_SECONDS:
                    event = replace(self.current, rate_per_second=None)
                    self._emit(event, now)
