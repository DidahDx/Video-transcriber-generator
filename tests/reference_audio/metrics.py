from tests.reference_audio.constants import (
    ANCHOR_AFTER_SECONDS,
    ANCHOR_BEFORE_SECONDS,
    MIN_ANCHOR_TOKEN_RECALL,
)
from tests.reference_audio.references import normalized_tokens, reference_lines


def edit_distance(reference: list[str], prediction: list[str]) -> int:
    previous = list(range(len(prediction) + 1))
    for row, expected in enumerate(reference, 1):
        current = [row]
        for column, observed in enumerate(prediction, 1):
            current.append(
                min(
                    previous[column] + 1,
                    current[-1] + 1,
                    previous[column - 1] + (expected != observed),
                )
            )
        previous = current
    return previous[-1]


def sequence_recall(reference: list[str], prediction: list[str]) -> float:
    if not reference:
        return 1.0
    previous = [0] * (len(prediction) + 1)
    for expected in reference:
        current = [0]
        for column, observed in enumerate(prediction, 1):
            current.append(
                previous[column - 1] + 1
                if expected == observed
                else max(previous[column], current[-1])
            )
        previous = current
    return previous[-1] / len(reference)


def score_anchor(anchor: dict, transcript) -> dict:
    start = anchor["start"]
    observed = [
        token
        for segment in transcript.segments
        for word in segment.words
        if start - ANCHOR_BEFORE_SECONDS <= word.start <= start + ANCHOR_AFTER_SECONDS
        for token in normalized_tokens(word.text)
    ]
    recall = sequence_recall(normalized_tokens(anchor["text"]), observed)
    return {**anchor, "token_recall": recall, "passed": recall >= MIN_ANCHOR_TOKEN_RECALL}


def score_reference(case: dict, transcript) -> dict:
    expected = normalized_tokens(" ".join(line.text for line in reference_lines(case)))
    prediction = normalized_tokens(" ".join(segment.text for segment in transcript.segments))
    anchors = [score_anchor(anchor, transcript) for anchor in case["anchors"]]
    return {
        "reference_words": len(expected),
        "predicted_words": len(prediction),
        "word_error_rate_against_user_reference": edit_distance(expected, prediction)
        / len(expected),
        "anchor_coverage": sum(item["passed"] for item in anchors) / len(anchors),
        "minimum_anchor_coverage": case["minimum_anchor_coverage"],
        "anchors": anchors,
        "reference_status": "user_supplied_unverified_approximate_timestamps",
        "sound_event_labels_evaluated": False,
    }
