from dataclasses import dataclass

from transcriber.exporting.constants import (
    MAX_CUE_CHARACTERS,
    MAX_CUE_PAUSE_SECONDS,
    MAX_CUE_SECONDS,
)
from transcriber.transcripts.models import Transcript, Word
from transcriber.transcripts.provenance import METHOD_ALIGNED_TEXT


@dataclass
class Cue:
    start: float
    end: float
    text: str


def needs_new_cue(group: list[Word], word: Word) -> bool:
    if not group:
        return False
    return (
        len("".join(w.text for w in group) + word.text) > MAX_CUE_CHARACTERS
        or word.end - group[0].start > MAX_CUE_SECONDS
        or word.start - group[-1].end >= MAX_CUE_PAUSE_SECONDS
    )


def group_words(words: list[Word]) -> list[Cue]:
    groups = []
    group = []
    for word in words:
        if needs_new_cue(group, word):
            groups.append(group)
            group = []
        group.append(word)
    if group:
        groups.append(group)
    return [Cue(g[0].start, g[-1].end, "".join(w.text for w in g).strip()) for g in groups]


def subtitle_cues(transcript: Transcript) -> list[Cue]:
    if transcript.generation["method"] == METHOD_ALIGNED_TEXT:
        return [Cue(s.start, s.end, s.text) for s in transcript.segments if s.end > s.start]
    cues = []
    for segment in transcript.segments:
        # Keep the recognized text even when word timing is unusable.
        if not segment.words or any(w.start == w.end for w in segment.words):
            cues.append(Cue(segment.start, segment.end, segment.text))
        else:
            cues.extend(group_words(segment.words))
    return [cue for cue in cues if cue.text and cue.end > cue.start]
