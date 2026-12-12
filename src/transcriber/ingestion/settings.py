from dataclasses import dataclass

from transcriber.ingestion.constants import (
    DEFAULT_DOWNLOAD_DEADLINE_SECONDS,
    DEFAULT_MAX_DURATION_SECONDS,
    DEFAULT_MAX_INPUT_MIB,
    MIB,
)


@dataclass(frozen=True)
class InputLimits:
    max_bytes: int = DEFAULT_MAX_INPUT_MIB * MIB
    max_duration: float = DEFAULT_MAX_DURATION_SECONDS
    download_deadline: float = DEFAULT_DOWNLOAD_DEADLINE_SECONDS
    allow_private_network: bool = False
