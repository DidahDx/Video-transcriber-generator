import json
from pathlib import Path

import pytest

from tests.reference_audio.references import load_cases

CASES = load_cases()
pytestmark = pytest.mark.live_audio


@pytest.fixture(
    scope="module",
    params=CASES or [None],
    ids=lambda case: case["id"] if case else "private-fixtures-missing",
)
def live_case(request, pytestconfig, tmp_path_factory):
    directory = pytestconfig.getoption("--reference-artifacts")
    live = pytestconfig.getoption("--run-live-audio")
    if request.param is None:
        message = "Restore the local references and cases.json under tests/fixtures/references/."
        if live or directory:
            pytest.fail(message)
        pytest.skip(message)
    if directory:
        from tests.reference_audio.artifacts import evaluate_artifacts

        return evaluate_artifacts(
            request.param, Path(directory), pytestconfig.getoption("--audio-test-vad")
        )
    if not live:
        pytest.skip("Actual media tests require --run-live-audio, network access and model weights")
    from tests.reference_audio.live_runner import evaluate_case

    return evaluate_case(
        request.param,
        tmp_path_factory.mktemp(request.param["id"]),
        pytestconfig.getoption("--audio-test-model"),
        pytestconfig.getoption("--audio-test-vad"),
    )


def test_actual_source_and_all_exports(live_case):
    case = live_case["case"]
    selected = (
        live_case["case"]["recommended_vad"]
        if len(live_case["results"]) > 1
        else next(iter(live_case["results"]))
    )
    result = live_case["results"][selected]
    assert "error" not in result, f"Recognition failed: {result.get('error')}"
    transcript = result["transcript"]
    assert transcript.source["provider"] == "youtube"
    assert transcript.source["id"] == case["id"]
    assert (
        case["min_duration_seconds"]
        <= transcript.audio["duration_seconds"]
        <= case["max_duration_seconds"]
    )
    assert transcript.segments, "No audio was recognized; retrieval alone is not enough"
    assert {path.suffix for path in result["paths"]} == {".txt", ".json", ".srt", ".vtt"}
    data = json.loads(next(path for path in result["paths"] if path.suffix == ".json").read_text())
    assert data["complete"] is True


def test_recommended_or_selected_profile_covers_reference_anchors(live_case):
    # Grade the researched case-specific setting; retain both profiles' actual reports.
    selected = (
        live_case["case"]["recommended_vad"]
        if len(live_case["results"]) > 1
        else next(iter(live_case["results"]))
    )
    result = live_case["results"][selected]
    assert "error" not in result, f"Recognition failed: {result.get('error')}"
    report = result["report"]
    assert report["anchor_coverage"] >= report["minimum_anchor_coverage"], (
        f"{live_case['case']['id']} VAD {selected}: anchor coverage "
        f"{report['anchor_coverage']:.0%} < {report['minimum_anchor_coverage']:.0%}. "
        f"Recognition-quality failure; see {result['report_path']} and other profile reports."
    )
