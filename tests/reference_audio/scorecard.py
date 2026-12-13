"""Score timestamped local transcript exports against an independent reference."""

import argparse
import json
import math
from difflib import SequenceMatcher
from pathlib import Path
from statistics import median

from tests.reference_audio.metrics import edit_distance
from tests.reference_audio.references import normalized_tokens
from transcriber.exporting.verify import verify_bundle

P95 = 0.95


def timing_matches(reference: dict, transcript: dict) -> dict:
    words = [
        (token, word)
        for segment in transcript["segments"]
        for word in segment["words"]
        for token in normalized_tokens(word["text"])
    ]
    expected = normalized_tokens(reference["text"])
    matcher = SequenceMatcher(None, expected, [token for token, _ in words], autojunk=False)
    aligned = {
        block.a + offset: words[block.b + offset][1]
        for block in matcher.get_matching_blocks()
        for offset in range(block.size)
    }
    anchors = reference.get("word_anchors", [])
    errors = [
        abs(aligned[anchor["word_index"]][boundary] - anchor[boundary])
        for anchor in anchors
        if anchor["word_index"] in aligned
        for boundary in ("start", "end")
    ]
    return {
        "anchor_count": len(anchors),
        "matched_anchor_count": len(errors) // 2,
        "matched_anchor_fraction": len(errors) / (2 * len(anchors)) if anchors else None,
        "median_boundary_error_seconds": median(errors) if errors else None,
        "p95_boundary_error_seconds": sorted(errors)[math.ceil(P95 * len(errors)) - 1]
        if errors
        else None,
    }


def score(reference: dict, transcript: dict) -> dict:
    expected = normalized_tokens(reference["text"])
    predicted = normalized_tokens(transcript["text"])
    characters = list("".join(expected))
    duration = transcript["audio"]["duration_seconds"]
    return {
        "slice": reference["slice"],
        "source_sha256": transcript["source"]["sha256"],
        "model_provenance": transcript["engine"].get("model_provenance"),
        "audio_seconds": duration,
        "reference_words": len(expected),
        "word_error_rate": edit_distance(expected, predicted) / len(expected) if expected else None,
        "character_error_rate": edit_distance(characters, list("".join(predicted)))
        / len(characters)
        if characters
        else None,
        "false_words_per_minute": len(predicted) * 60 / duration
        if not expected and duration > 0
        else None,
        "timing": timing_matches(reference, transcript),
    }


def verify_smoke(path: Path, transcript: dict, reference: dict) -> None:
    receipt = verify_bundle(path.with_suffix(".manifest"), ["json"])
    assert transcript["source"]["sha256"] == reference["source_sha256"]
    assert transcript["engine"]["model_provenance"]["revision"] == reference["model_revision"]
    assert receipt["model_provenance"] == transcript["engine"]["model_provenance"]
    assert receipt["speech_outcome"] == transcript["speech_outcome"]
    assert transcript["speech_outcome"]["status"] == "recognized"
    phrase = " ".join(normalized_tokens(reference["required_phrase"]))
    assert phrase in " ".join(normalized_tokens(transcript["text"]))
    starts = [word["start"] for segment in transcript["segments"] for word in segment["words"]]
    assert starts and starts == sorted(starts)
    assert 0 <= starts[0] <= starts[-1] <= transcript["audio"]["duration_seconds"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--verify-smoke", action="store_true")
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    transcript = json.loads(args.transcript.read_text(encoding="utf-8"))
    if args.verify_smoke:
        verify_smoke(args.transcript, transcript, reference)
    elif transcript["source"]["sha256"] != reference["source_sha256"]:
        parser.error("The reference and transcript identify different input bytes.")
    print(json.dumps(score(reference, transcript), indent=2))


if __name__ == "__main__":
    main()
