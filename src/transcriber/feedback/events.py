from dataclasses import asdict, dataclass
from typing import Protocol

from transcriber.feedback.constants import ELAPSED_DECIMAL_DIGITS


@dataclass(frozen=True)
class ProgressEvent:
    stage: str
    message: str
    completed: float | None = None
    total: float | None = None
    unit: str | None = None
    rate_per_second: float | None = None
    total_is_estimate: bool = False
    transferred_bytes: int | None = None

    def to_dict(self, elapsed: float) -> dict:
        return {
            "type": "progress",
            **asdict(self),
            "elapsed_seconds": round(elapsed, ELAPSED_DECIMAL_DIGITS),
        }


class Feedback(Protocol):
    def __call__(self, message: str) -> None: ...

    def update(
        self,
        stage: str,
        message: str,
        completed: float | None = None,
        total: float | None = None,
        unit: str | None = None,
        rate_per_second: float | None = None,
        total_is_estimate: bool = False,
        transferred_bytes: int | None = None,
    ) -> None: ...
