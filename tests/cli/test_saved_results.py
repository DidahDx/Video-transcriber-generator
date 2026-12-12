import json

from transcriber.cli.app import main
from transcriber.exporting.writer import export_transcript


def test_verify_reexport_and_detect_changed_export(transcript, tmp_path, capsys):
    transcript.source.update(provider="local", id="sample")
    transcript.run["id"] = "original"
    (source,) = export_transcript(transcript, tmp_path, "initial", ["json"], False)
    receipt = source.with_suffix(".manifest")

    assert main(["verify-exports", str(receipt), "--formats", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["verified"] is True

    output = tmp_path / "rendered"
    assert main(["reexport", str(source), "--formats", "json,srt", "-o", str(output)]) == 0
    capsys.readouterr()
    (saved,) = output.glob("*.json")
    reexported = json.loads(saved.read_text())
    original = json.loads(source.read_text())
    assert reexported["segments"] == original["segments"]
    assert reexported["run"]["original_run_id"] == original["run"]["id"]
    assert (
        main(["verify-exports", str(saved.with_suffix(".manifest")), "--formats", "json,srt"]) == 0
    )
    capsys.readouterr()

    saved.with_suffix(".srt").write_text("changed")
    assert (
        main(["verify-exports", str(saved.with_suffix(".manifest")), "--error-format", "json"]) == 1
    )
    assert json.loads(capsys.readouterr().err)["code"] == "BUNDLE_INVALID"


def test_rejects_filename_outside_bundle(transcript, tmp_path, capsys):
    (saved,) = export_transcript(transcript, tmp_path, "initial", ["json"], False)
    path = saved.with_suffix(".manifest")
    manifest = json.loads(path.read_text())
    manifest["files"][0]["filename"] = "../initial.json"
    path.write_text(json.dumps(manifest))
    assert main(["verify-exports", str(path)]) == 1
    assert "BUNDLE_INVALID" in capsys.readouterr().err
