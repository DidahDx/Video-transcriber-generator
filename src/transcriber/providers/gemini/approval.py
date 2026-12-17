"""User approval is bound to this invocation. No CLI flag or saved preference approves it."""

import sys
from dataclasses import dataclass

from transcriber.errors import TranscriptionError
from transcriber.providers.gemini.constants import (
    APPROVAL_REQUIRED,
    ESTIMATED_USD_PER_MINUTE,
    MODEL,
)


@dataclass(frozen=True)
class Plan:
    profile: str
    source: str
    start: float
    seconds: float
    size: int
    language: str | None

    @property
    def estimated_usd(self):
        return round(self.seconds * ESTIMATED_USD_PER_MINUTE / 60, 8)

    def describe(self):
        return (
            f"Send {self.source} to Google ({MODEL}) using profile {self.profile}? "
            f"Audio only, {self.start:.3f}–{self.start + self.seconds:.3f} seconds, "
            f"{self.size:,} WAV bytes, language: {self.language or 'automatic'}. "
            f"Estimated paid cost: US${self.estimated_usd:.6f} at "
            f"US${ESTIMATED_USD_PER_MINUTE}/min. Free quota may apply. "
            "This is not a cap. Actual cost depends on usage and your Google plan. "
            "Google may use free-tier inputs and outputs for product improvement and human review. "
            "Do not send personal, confidential or sensitive material. "
            "Stopping after upload cannot recall audio."
        )


def approve(plan, *, browser=False):
    if browser or not (sys.stdin.isatty() and sys.stderr.isatty()):
        from transcriber.providers.gemini.review import review

        approved = review(plan.describe())
    else:
        print(plan.describe(), file=sys.stderr)
        print(
            "Type SEND to authorize this upload and any Google charges:",
            file=sys.stderr,
            flush=True,
        )
        try:
            approved = input().strip() == "SEND"
        except EOFError:
            approved = False
    if not approved:
        raise TranscriptionError(APPROVAL_REQUIRED)
