import json

import pytest

from tests.reference_audio.artifacts import read_transcript


@pytest.mark.parametrize(
    "payload",
    [
        {"reference": "user supplied text", "complete": False},
        {"complete": True, "engine": {"name": "reference"}},
    ],
)
def test_reference_text_cannot_masquerade_as_generated_audio(payload, tmp_path):
    path = tmp_path / "reference.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        read_transcript(path)


def test_failed_candidate_has_no_fabricated_transcript(monkeypatch, tmp_path):
    from tests.reference_audio.live_runner import record_failed_variant
    from transcriber.diagnostics.messages import TIMESTAMP_INVALID
    from transcriber.errors import TranscriptionError

    monkeypatch.setattr("tests.reference_audio.live_runner.REPORT_DIRECTORY", tmp_path)
    result = record_failed_variant(
        {"id": "test-case"}, "off", TranscriptionError(TIMESTAMP_INVALID)
    )
    assert "transcript" not in result
    assert result["error"]["status"] == "failed"
    assert result["error"]["error_code"] == "TIMESTAMP_INVALID"
    assert json.loads(result["report_path"].read_text())["status"] == "failed"
