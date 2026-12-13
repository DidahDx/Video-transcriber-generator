import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from unicodedata import category

import numpy as np

from transcriber.alignment.constants import (
    MAX_ALIGNED_WORD_SECONDS,
    MAX_TEXT_BYTES,
    MIN_WORD_EVIDENCE,
    STRIDE_SAMPLES,
)
from transcriber.alignment.ctc import token_spans
from transcriber.alignment.spoken_numbers import expand_spoken_numbers
from transcriber.audio.constants import SAMPLE_RATE
from transcriber.diagnostics.messages import ALIGNMENT_TEXT_INVALID
from transcriber.errors import TranscriptionError
from transcriber.transcription.windows import SampleRange
from transcriber.transcripts.models import Word


@dataclass(frozen=True)
class ReferenceText:
    lines: list[str]
    sha256: str


@dataclass
class EncodedText:
    targets: list[int] = field(default_factory=list)
    groups: list[list[tuple[str, slice]]] = field(default_factory=list)

    def add_line(self, line: str, vocab: dict[str, int]) -> None:
        words = [(word, encode_word(word, vocab)) for word in line.split()]
        spans = []
        if words and all(tokens for _, tokens in words) and not line.strip().startswith("["):
            for word, tokens in words:
                if self.targets:
                    self.targets.append(vocab["|"])
                start = len(self.targets)
                self.targets.extend(tokens)
                spans.append((word, slice(start, len(self.targets))))
        self.groups.append(spans)

    def align(self, scores, centers, vocab, selected: SampleRange) -> list[list[Word]]:
        spans = token_spans(scores, self.targets, vocab["<pad>"])
        return [
            align_word_group(group, spans, centers, selected) if spans else []
            for group in self.groups
        ]


def read_reference(path: Path) -> ReferenceText:
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_TEXT_BYTES + 1)
        if len(raw) > MAX_TEXT_BYTES:
            raise TranscriptionError(ALIGNMENT_TEXT_INVALID)
        lines = [line for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    except (OSError, UnicodeError) as error:
        raise TranscriptionError(ALIGNMENT_TEXT_INVALID) from error
    if not lines or "\0" in "".join(lines):
        raise TranscriptionError(ALIGNMENT_TEXT_INVALID)
    return ReferenceText(lines, hashlib.sha256(raw).hexdigest())


def encode_word(word: str, vocab: dict[str, int]) -> list[int]:
    tokens = []
    for character in expand_spoken_numbers(word.replace("’", "'")):
        if character == "'" or character.isalpha():
            index = vocab.get(character.upper())
            if index is None:
                return []
            tokens.append(index)
        elif not category(character).startswith(("P", "S")):
            return []
    return tokens


def align_word_group(group, spans, centers: np.ndarray, selected: SampleRange) -> list[Word]:
    words = []
    for text, bounds in group:
        tokens = spans[bounds]
        if not tokens or sum(token.evidence for token in tokens) / len(tokens) < MIN_WORD_EVIDENCE:
            return []
        half_stride = STRIDE_SAMPLES // 2
        start = max(selected.start, centers[tokens[0].start] - half_stride) / SAMPLE_RATE
        end = min(selected.end, centers[tokens[-1].end - 1] + half_stride) / SAMPLE_RATE
        if not 0 < end - start <= MAX_ALIGNED_WORD_SECONDS:
            return []
        words.append(Word((" " if words else "") + text, start, end))
    return words
