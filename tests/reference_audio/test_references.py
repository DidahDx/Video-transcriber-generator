import pytest

from tests.reference_audio.metrics import edit_distance, score_reference, sequence_recall
from tests.reference_audio.references import (
    load_cases,
    normalized_tokens,
    parse_reference,
    reference_lines,
)
from transcriber.transcripts.models import Segment, Transcript, Word


def test_both_requested_urls_and_full_references_are_registered():
    cases = load_cases()
    if not cases:
        pytest.skip("Local user reference fixtures are unavailable")
    assert {case["id"] for case in cases} == {"hz1_UhKSKGQ", "ZvqYNSnsIDY"}
    assert {case["use_case"] for case in cases} == {"music_singing", "spoken_studio_tour"}
    for case in cases:
        assert case["url"].endswith(case["id"])
        lines = reference_lines(case)
        assert lines[-1].start == (172 if case["id"] == "hz1_UhKSKGQ" else 1809)
        assert len(lines) >= (29 if case["id"] == "hz1_UhKSKGQ" else 286)


def test_sound_tags_are_not_mistaken_for_recognized_lyrics():
    assert normalized_tokens("[music and singing] Can you love? [applause]") == [
        "can",
        "you",
        "love",
    ]
    assert normalized_tokens("[music]") == []
    lines = parse_reference("[1:25] [music]\n[1:25] A lyric\n")
    assert [line.start for line in lines] == [85, 85]


def test_backward_reference_time_is_rejected():
    with pytest.raises(ValueError):
        parse_reference("[0:20] Later\n[0:10] Earlier")


def test_word_error_distance_counts_missing_and_inserted_tokens():
    assert edit_distance(["one", "two", "three"], ["one", "four"]) == 2
    assert edit_distance(["one"], []) == 1
    assert sequence_recall(["one", "two"], ["two", "one"]) == 0.5


@pytest.fixture
def synthetic_case(monkeypatch, tmp_path):
    reference = tmp_path / "sample.txt"
    reference.write_text("[0:09] Red green blue\n", encoding="utf-8")
    monkeypatch.setattr("tests.reference_audio.references.REFERENCE_DIRECTORY", tmp_path)
    return {
        "reference_file": reference.name,
        "minimum_anchor_coverage": 0.6,
        "anchors": [{"start": 9, "text": "Red green blue"}],
    }


def test_empty_recognition_cannot_pass_reference_quality(synthetic_case):
    case = synthetic_case
    empty = Transcript({}, {"duration_seconds": 179}, {}, "en", 1, [])
    score = score_reference(case, empty)
    assert score["anchor_coverage"] == 0
    assert score["word_error_rate_against_user_reference"] == 1


def test_correct_words_at_wrong_time_do_not_pass_anchor_checks(synthetic_case):
    case = synthetic_case
    transcript = Transcript(
        {},
        {"duration_seconds": 179},
        {},
        "en",
        1,
        [
            Segment(
                175,
                178,
                "Red green blue",
                [Word(" Red", 175, 176), Word(" green", 176, 177), Word(" blue", 177, 178)],
            ),
        ],
    )
    assert score_reference(case, transcript)["anchors"][0]["passed"] is False
