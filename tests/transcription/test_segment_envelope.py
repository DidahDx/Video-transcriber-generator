from types import SimpleNamespace

import pytest

from transcriber.errors import TranscriptionError
from transcriber.transcription.adapter import convert_segment
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def provider_segment(words):
    return SimpleNamespace(
        start=28.04,
        end=32.68,
        text="A timed phrase",
        words=words,
        avg_logprob=-0.1,
        no_speech_prob=0,
    )


def word(start, end):
    return SimpleNamespace(word=" phrase", start=start, end=end, probability=0.9)


def test_segment_contains_provider_word_times_without_clamping():
    segment = convert_segment(provider_segment([word(28, 28.5), word(32.56, 32.76)]))
    assert (segment.start, segment.end) == (28, 32.76)
    assert (segment.provider_start, segment.provider_end) == (28.04, 32.68)
    assert segment.words[-1].end == 32.76
    validate_transcript(Transcript({}, {"duration_seconds": 40}, {}, "en", 1, [segment]))


def test_expanded_envelope_does_not_hide_invalid_word_order():
    segment = convert_segment(provider_segment([word(30, 31), word(29, 30)]))
    with pytest.raises(TranscriptionError):
        validate_transcript(Transcript({}, {"duration_seconds": 40}, {}, "en", 1, [segment]))


def test_expanded_envelope_does_not_hide_out_of_duration_words():
    segment = convert_segment(provider_segment([word(30, 45)]))
    with pytest.raises(TranscriptionError):
        validate_transcript(Transcript({}, {"duration_seconds": 40}, {}, "en", 1, [segment]))
