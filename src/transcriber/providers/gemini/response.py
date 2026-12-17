"""Convert Gemini verbatim word annotations into original-clock transcript segments."""

import re

from transcriber.errors import TranscriptionError
from transcriber.exporting.cues import needs_new_cue
from transcriber.providers.gemini.constants import BAD_RESPONSE, MAX_WORDS
from transcriber.transcripts.models import Segment, Word

DURATION = re.compile(r"[0-9]{1,5}(?:\.[0-9]{1,9})?s")
LANGUAGE = re.compile(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*")


def seconds(value):
    if not DURATION.fullmatch(value):
        raise ValueError
    return float(value[:-1])


def timed_words(content, offset, duration):
    text = content["text"]
    if not isinstance(text, str):
        raise ValueError
    cursor = 0
    words = []
    for item in content.get("annotations", []):
        if item["type"] != "word_info":
            continue
        token = item["text"].strip()
        start = seconds(item["start_offset"])
        end = seconds(item["end_offset"])
        if not token or not 0 <= start < end <= duration:
            raise ValueError
        # Slice the original text to preserve spaces, punctuation and non-Latin scripts.
        index = text.index(token, cursor)
        if any(c.isalnum() for c in text[cursor:index]):
            raise ValueError
        stop = index + len(token)
        piece = " ".join(text[cursor:stop].splitlines())
        words.append(Word(piece, offset + start, offset + end))
        cursor = stop
    if any(c.isalnum() for c in text[cursor:]) or (text.strip() and not words):
        raise ValueError
    if words:
        words[-1].text += " ".join(text[cursor:].splitlines()).rstrip()
    return words


def segment(group):
    return Segment(
        group[0].start,
        group[-1].end,
        "".join(w.text for w in group).strip(),
        group,
        timing_method="gemini-word",
    )


def parse_response(response, offset, duration):
    try:
        if response["status"] != "completed":
            raise ValueError
        contents = [
            content
            for step in response["steps"]
            if step["type"] == "model_output"
            for content in step["content"]
            if content["type"] == "text"
        ]
        if not contents:
            raise ValueError
        return _segments(contents, offset, duration)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        pass
    raise TranscriptionError(BAD_RESPONSE)


def _segments(contents, offset, duration):
    segments = []
    previous = offset
    languages = []
    count = 0
    for content in contents:
        group = []
        for word in timed_words(content, offset, duration):
            count += 1
            if word.start < previous or count > MAX_WORDS:
                raise ValueError
            previous = word.end
            if needs_new_cue(group, word):
                segments.append(segment(group))
                group = []
            group.append(word)
        if group:
            segments.append(segment(group))
        for item in content.get("annotations", []):
            code = item.get("language_code")
            if code and LANGUAGE.fullmatch(code) and code not in languages:
                languages.append(code)
    return segments, languages
