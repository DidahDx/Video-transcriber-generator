from types import SimpleNamespace

import numpy as np

from transcriber.alignment.ctc import token_spans
from transcriber.alignment.text import EncodedText, encode_word
from transcriber.transcription.windows import SampleRange


def emissions(labels, alphabet_size):
    probabilities = np.full((len(labels), alphabet_size), 0.01)
    probabilities[np.arange(len(labels)), labels] = 0.96
    return np.log(probabilities)


def test_same_ctc_label_needs_an_intervening_blank():
    assert token_spans(emissions([1, 1], 2), [1, 1], 0) == []
    first, second = token_spans(emissions([0, 1, 0, 1, 0], 2), [1, 1], 0)
    assert (first.start, first.end, second.start, second.end) == (1, 2, 3, 4)


def test_preserves_punctuation_and_rejects_unsupported_or_weak_lines():
    model = SimpleNamespace(vocab={"<pad>": 0, "|": 1, "A": 2, "B": 3})
    encoded = EncodedText()
    for line in ("A!", "Ω", "B?"):
        encoded.add_line(line, model.vocab)
    assert encoded.targets == [2, 1, 3]
    scores = emissions([0, 2, 1, 0, 0], 4)
    centers = 16000 + np.arange(len(scores)) * 320 + 200
    aligned, unsupported, weak = encoded.align(
        scores, centers, model.vocab, SampleRange(16000, 18000)
    )
    assert [word.text for word in aligned] == ["A!"]
    assert 1 < aligned[0].start < aligned[0].end
    assert unsupported == weak == []


def test_known_lyrics_can_encode_numbers_without_changing_reference_text():
    vocab = {letter: index for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ|")}
    assert encode_word("B2", vocab) == encode_word("Btwo", vocab)
    assert encode_word("35", vocab) == encode_word("thirtyfive", vocab)
    assert encode_word("123", vocab) == []
    encoded = EncodedText()
    encoded.add_line("Track 2", vocab)
    assert [word for word, _ in encoded.groups[0]] == ["Track", "2"]


def test_ctc_backtracking_handles_more_than_255_states():
    labels = [1, 2] * 80
    spans = token_spans(emissions(labels, 3), labels, blank=0)
    assert len(spans) == len(labels)
    assert spans[-1].end == len(labels)
