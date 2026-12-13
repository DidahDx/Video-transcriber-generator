from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

from transcriber.feedback.constants import (
    DOWNLOAD_COMPLETE_STAGE,
    MODEL_DOWNLOAD_COMPLETE_STAGE,
    PROGRESS_REFRESH_PER_SECOND,
)
from transcriber.feedback.events import ProgressEvent
from transcriber.feedback.rates import format_download_amount, format_download_rate


class TerminalProgress:
    def __init__(self, stream):
        self.display = Progress(
            SpinnerColumn(),
            TextColumn("{task.description}", markup=False),
            BarColumn(),
            TaskProgressColumn(),
            TextColumn("{task.fields[download_amount]}", markup=False),
            TextColumn("{task.fields[download_rate]}", markup=False),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=Console(file=stream),
            transient=True,
            refresh_per_second=PROGRESS_REFRESH_PER_SECOND,
            redirect_stdout=False,
            redirect_stderr=False,
        )
        self.task_id = None
        self.stage = None

    def start(self):
        self.display.start()

    def stop(self):
        self.display.stop()

    def show(self, event: ProgressEvent):
        if event.stage in {DOWNLOAD_COMPLETE_STAGE, MODEL_DOWNLOAD_COMPLETE_STAGE}:
            amount = format_download_amount(event)
            speed = format_download_rate(event.rate_per_second, event.unit)
            self.display.console.print(
                " | ".join(part for part in (event.message, amount, speed) if part), markup=False
            )
            return
        if self.stage != event.stage:
            if self.task_id is not None:
                self.display.remove_task(self.task_id)
            self.task_id = self.display.add_task(
                event.message, total=event.total, download_rate="", download_amount=""
            )
            self.stage = event.stage
        self.display.update(
            self.task_id,
            description=event.message,
            completed=event.completed or 0,
            total=event.total,
            download_rate=format_download_rate(event.rate_per_second, event.unit),
            download_amount=format_download_amount(event),
        )
