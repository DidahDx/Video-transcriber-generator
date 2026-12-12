from dataclasses import dataclass

import numpy as np

from transcriber.alignment.constants import MAX_TRELLIS_CELLS
from transcriber.diagnostics.messages import ALIGNMENT_LIMIT
from transcriber.errors import TranscriptionError


@dataclass(frozen=True)
class TokenSpan:
    start: int
    end: int
    evidence: float


def best_path(scores: np.ndarray, targets: list[int], blank: int) -> np.ndarray | None:
    """Viterbi over the CTC sequence with alternating blank and target states."""
    if not targets or len(targets) > len(scores):
        return None
    labels = np.full(2 * len(targets) + 1, blank)
    labels[1::2] = targets
    if len(scores) * len(labels) > MAX_TRELLIS_CELLS:
        raise TranscriptionError(ALIGNMENT_LIMIT)
    skip = (labels[2:] != blank) & (labels[2:] != labels[:-2])
    back = np.empty((len(scores), len(labels)), dtype=np.uint8)
    previous = np.full(len(labels), -np.inf)
    previous[0] = 0
    choices = np.full((3, len(labels)), -np.inf)
    indices = np.arange(len(labels))
    for frame, row in enumerate(scores):
        choices[0] = previous
        choices[1, 1:] = previous[:-1]
        choices[2, 2:] = np.where(skip, previous[:-2], -np.inf)
        step = choices.argmax(axis=0)
        back[frame] = step
        previous = choices[step, indices] + row[labels]
    state = len(labels) - (1 if previous[-1] >= previous[-2] else 2)
    if not np.isfinite(previous[state]):
        return None
    states = np.empty(len(scores), dtype=int)
    for frame in range(len(scores) - 1, -1, -1):
        states[frame] = state
        state -= int(back[frame, state])
    return states


def token_spans(scores: np.ndarray, targets: list[int], blank: int) -> list[TokenSpan]:
    states = best_path(scores, targets, blank)
    if states is None:
        return []
    changes = np.flatnonzero(np.diff(states)) + 1
    boundaries = [0, *changes, len(states)]
    spans = []
    for start, end in zip(boundaries, boundaries[1:], strict=False):
        state = states[start]
        if state % 2:
            label = targets[state // 2]
            evidence = float(np.exp(scores[start:end, label].max()))
            spans.append(TokenSpan(int(start), int(end), evidence))
    return spans
