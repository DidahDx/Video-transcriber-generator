from dataclasses import dataclass, replace

from transcriber.audio.constants import SAMPLE_RATE
from transcriber.transcription.constants import SEAM_WORD_OVERLAP_FRACTION
from transcriber.transcription.windows import InferenceWindow
from transcriber.transcripts.models import Segment, Word


def offset_segment(segment: Segment, offset: float) -> Segment:
    return replace(
        segment,
        start=segment.start + offset,
        end=segment.end + offset,
        provider_start=None if segment.provider_start is None else segment.provider_start + offset,
        provider_end=None if segment.provider_end is None else segment.provider_end + offset,
        words=[replace(w, start=w.start + offset, end=w.end + offset) for w in segment.words],
    )


def trim_to_words(segment: Segment, words: list[Word]) -> Segment:
    return replace(
        segment,
        start=min(word.start for word in words),
        end=max(word.end for word in words),
        text="".join(word.text for word in words).strip(),
        words=words,
    )


@dataclass
class SongBoundary:
    """Keep only the two observations straddling an audio window cut."""

    pending: Word | None = None
    cut: int | None = None

    def include(self, word: Word, window: InferenceWindow) -> bool:
        if window.owns(word.start, word.end):
            return True
        left = window.owned.start / SAMPLE_RATE
        right = window.owned.end / SAMPLE_RATE
        if word.start < right < word.end:
            self.pending, self.cut = word, window.owned.end
        if word.start < left < word.end and self.cut == window.owned.start:
            previous, self.pending = self.pending, None
            return previous is not None and same_word_at_seam(previous, word)
        return False


def owned_segment(
    segment: Segment, window: InferenceWindow, boundary: SongBoundary | None = None
) -> Segment | None:
    segment = offset_segment(segment, window.context.start / SAMPLE_RATE)
    if not segment.words:
        return segment if window.owns(segment.start, segment.end) else None
    if boundary is None:
        words = [word for word in segment.words if window.owns(word.start, word.end)]
    else:
        words = [word for word in segment.words if boundary.include(word, window)]
    if not words:
        return None
    if len(words) == len(segment.words):
        return segment
    return trim_to_words(segment, words)


def same_word_at_seam(previous: Word, following: Word) -> bool:
    if previous.text.strip().casefold() != following.text.strip().casefold():
        return False
    overlap = min(previous.end, following.end) - max(previous.start, following.start)
    longest = max(previous.end - previous.start, following.end - following.start)
    return overlap > 0 and overlap >= longest * SEAM_WORD_OVERLAP_FRACTION


def append_window(segments: list[Segment], following: list[Segment]) -> None:
    if segments and following and segments[-1].words and following[0].words:
        previous_word = segments[-1].words[-1]
        first = following[0]
        if same_word_at_seam(previous_word, first.words[0]):
            if len(first.words) == 1:
                following.pop(0)
            else:
                following[0] = trim_to_words(first, first.words[1:])
    segments.extend(following)
