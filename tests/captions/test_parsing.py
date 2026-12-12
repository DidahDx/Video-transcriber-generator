import json

import pytest

from transcriber.captions.errors import CaptionUnavailable
from transcriber.captions.parsing import parse_captions


def test_json3_preserves_cue_times_without_inventing_word_times():
    text = json.dumps(
        {
            "events": [
                {"tStartMs": 2000, "dDurationMs": 1500, "segs": [{"utf8": "Hello &amp; world"}]}
            ]
        }
    )
    segments = parse_captions(text, "json3")
    assert (segments[0].start, segments[0].end) == (2, 3.5)
    assert segments[0].text == "Hello & world"
    assert segments[0].words == []


def test_vtt_removes_formatting_tags_and_preserves_annotations():
    text = "WEBVTT\n\n1\n00:02.000 --> 00:04.000 align:start\n<c>Hello</c> [music]\n"
    segment = parse_captions(text, "vtt")[0]
    assert (segment.start, segment.end, segment.text) == (2, 4, "Hello [music]")


@pytest.mark.parametrize("text", ["", "{}", '{"events":[{"tStartMs":1,"segs":[{"utf8":"Hi"}]}]}'])
def test_missing_caption_data_or_duration_is_not_fabricated(text):
    with pytest.raises(CaptionUnavailable):
        parse_captions(text, "json3")
