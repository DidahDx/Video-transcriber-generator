import hashlib
import json
import math
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from transcriber.alignment.constants import MAX_TEXT_BYTES
from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import ALIGNMENT_ANCHORS_INVALID
from transcriber.errors import TranscriptionError
from transcriber.transcription.windows import SampleRange


@dataclass(frozen=True)
class Anchors:
    starts: list[tuple[int, int]]
    sha256: str
    reviewed: dict[int, int]

    def reviewed_intervals(self, selected: SampleRange) -> dict[int, SampleRange]:
        ranges = {line: SampleRange(sample, self.reviewed[line]) for line, sample in self.starts}
        if any(span.start < selected.start or span.end > selected.end for span in ranges.values()):
            raise TranscriptionError(ALIGNMENT_ANCHORS_INVALID)
        return ranges

    def sections(self, selected: SampleRange, lines: list[str]):
        if any(not selected.start <= sample < selected.end for _, sample in self.starts):
            raise TranscriptionError(ALIGNMENT_ANCHORS_INVALID)
        if self.starts[0][0] > 0 and self.starts[0][1] == selected.start:
            raise TranscriptionError(ALIGNMENT_ANCHORS_INVALID)
        boundaries = list(self.starts)
        if boundaries[0][0] > 0:
            boundaries.insert(0, (0, selected.start))
        boundaries.append((len(lines), selected.end))
        for (line, start), (end_line, end) in pairwise(boundaries):
            yield SampleRange(start, end), lines[line:end_line]


def read_anchors(path: Path, line_count: int) -> Anchors:
    starts = []
    reviewed = {}
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_TEXT_BYTES + 1)
        if len(raw) > MAX_TEXT_BYTES:
            raise ValueError
        payload = json.loads(raw)
        if not isinstance(payload, list) or not payload:
            raise ValueError
        previous_line, previous_sample, previous_end = -1, -1, -1
        for anchor in payload:
            line = anchor["line"]
            seconds = anchor["start_seconds"]
            if type(line) is not int or type(seconds) not in (int, float):
                raise ValueError
            if not math.isfinite(seconds) or seconds < 0:
                raise ValueError
            sample = round(seconds * SAMPLE_RATE)
            if not previous_line < line - 1 < line_count or sample <= previous_sample:
                raise ValueError
            if "end_seconds" in anchor:
                end = anchor["end_seconds"]
                if type(end) not in (int, float) or not math.isfinite(end):
                    raise ValueError
                end_sample = round(end * SAMPLE_RATE)
                if not previous_end <= sample < end_sample:
                    raise ValueError
                reviewed[line - 1] = end_sample
                previous_end = end_sample
            starts.append((line - 1, sample))
            previous_line, previous_sample = starts[-1]
        if reviewed and len(reviewed) != len(starts):
            raise ValueError
    except (OSError, UnicodeError, ValueError, OverflowError, KeyError, TypeError) as exc:
        raise TranscriptionError(ALIGNMENT_ANCHORS_INVALID) from exc
    return Anchors(starts, hashlib.sha256(raw).hexdigest(), reviewed)
