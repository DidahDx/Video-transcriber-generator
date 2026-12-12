import hashlib
import json

import pytest

from transcriber.errors import TranscriptionError
from transcriber.exporting import writer
from transcriber.transcripts.provenance import METHOD_ALIGNED_TEXT, METHOD_YOUTUBE


@pytest.mark.parametrize(
    ("method", "engine", "status", "reason"),
    [
        ("audio-asr", {"inference_skipped": True}, "no_speech", "digital_silence"),
        (
            "audio-asr",
            {"vad": "silero", "duration_after_vad_seconds": 0},
            "no_speech",
            "vad_removed_all",
        ),
        ("audio-asr", {"vad": None}, "no_speech", "no_recognized_segments"),
        (METHOD_ALIGNED_TEXT, {}, "not_applicable", "supplied_text"),
        (METHOD_YOUTUBE, {}, "not_applicable", "caption_retrieval"),
    ],
)
def test_outcome_matches_transcript_and_manifest(
    transcript, tmp_path, method, engine, status, reason
):
    transcript.segments.clear()
    transcript.generation["method"] = method
    transcript.engine = engine
    paths = writer.export_transcript(transcript, tmp_path, "test", ["json", "srt"], False)
    result = json.loads(paths[0].read_text())
    marker = tmp_path / result["run"]["manifest_filename"]
    receipt = json.loads(marker.read_text())
    subtitle = paths[1].read_bytes()
    assert not subtitle.strip()
    assert receipt["files"][1]["bytes"] == len(subtitle)
    assert receipt["files"][1]["sha256"] == hashlib.sha256(subtitle).hexdigest()
    assert (
        receipt["speech_outcome"]
        == result["speech_outcome"]
        == {"status": status, "reason": reason, "segment_count": 0}
    )


def test_manifest_covers_requested_files_including_when_json_is_omitted(transcript, tmp_path):
    transcript.run["id"] = "full-run-id"
    transcript.engine["model_provenance"] = {"revision": "example"}
    paths = writer.export_transcript(transcript, tmp_path, "test", ["txt", "srt"], False)
    receipt = json.loads((tmp_path / "test.manifest").read_text())
    assert receipt["complete"] is True
    assert receipt["run_id"] == "full-run-id"
    assert receipt["model_provenance"] == {"revision": "example"}
    assert receipt["speech_outcome"]["status"] == "recognized"
    for path, entry in zip(paths, receipt["files"], strict=True):
        data = path.read_bytes()
        assert entry == {
            "format": path.suffix[1:],
            "filename": path.name,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }


@pytest.mark.parametrize("overwrite", [False, True])
def test_partial_publication_leaves_no_manifest(transcript, tmp_path, monkeypatch, overwrite):
    formats = ["txt", "json"]
    if overwrite:
        writer.export_transcript(transcript, tmp_path, "test", formats, False)
    publish = writer.publish_export

    def fail_second(temporary, target, replace):
        assert not (tmp_path / "test.manifest").exists()
        if target.suffix == ".json":
            raise OSError("simulated publish failure")
        publish(temporary, target, replace)

    monkeypatch.setattr(writer, "publish_export", fail_second)
    with pytest.raises(OSError, match="publish failure"):
        writer.export_transcript(transcript, tmp_path, "test", formats, overwrite)
    assert (tmp_path / "test.txt").is_file()
    assert not (tmp_path / "test.manifest").exists()
    assert not list(tmp_path.glob("*.tmp"))
    assert not list(tmp_path.glob("*.lock"))


def test_prepublication_failure_preserves_old_bundle(transcript, tmp_path, monkeypatch):
    writer.export_transcript(transcript, tmp_path, "test", ["txt"], False)
    original = {path: path.read_bytes() for path in tmp_path.iterdir()}

    def fail_manifest(*args):
        raise OSError("simulated manifest failure")

    monkeypatch.setattr(writer, "render_manifest", fail_manifest)
    with pytest.raises(OSError, match="manifest failure"):
        writer.export_transcript(transcript, tmp_path, "test", ["txt"], True)
    assert {path: path.read_bytes() for path in tmp_path.iterdir()} == original


def test_active_bundle_lock_is_preserved(transcript, tmp_path):
    lock = tmp_path / ".test.manifest.lock"
    lock.touch()
    with pytest.raises(TranscriptionError) as caught:
        writer.export_transcript(transcript, tmp_path, "test", ["txt"], True)
    assert caught.value.message.code == "OUTPUT_BUSY"
    assert list(tmp_path.iterdir()) == [lock]
