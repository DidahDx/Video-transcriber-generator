import json
from shutil import copytree

from faster_whisper.utils import available_models

from transcriber.cli.app import main
from transcriber.transcription.model_download import REQUIRED_CACHED_MODEL_FILES


def test_model_commands_share_a_cache_and_require_delete_confirmation(
    tmp_path, capsys, monkeypatch
):
    revision = "a" * 40
    repo = tmp_path / "models--Systran--faster-whisper-tiny"
    snapshot = repo / "snapshots" / revision
    snapshot.mkdir(parents=True)
    (repo / "refs").mkdir()
    (repo / "refs" / "main").write_text(revision, encoding="utf-8")
    for filename in REQUIRED_CACHED_MODEL_FILES:
        (snapshot / filename).write_bytes(b"fixture")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    model_dir = ["--model-dir", str(tmp_path)]

    assert main(["models", "list", *model_dir, "--json"]) == 0
    [entry] = json.loads(capsys.readouterr().out)["models"]
    assert entry["name"] == "tiny"
    assert entry["revision"] == revision
    assert entry["revisions"] == [revision]

    other = "b" * 40
    copytree(snapshot, snapshot.parent / other)
    assert main(["models", "list", *model_dir, "--json"]) == 0
    [entry] = json.loads(capsys.readouterr().out)["models"]
    assert set(entry["revisions"]) == {revision, other}
    assert main(["models", "check", "tiny", *model_dir, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["cached"] is True
    assert main(["models", "check", "tiny", *model_dir, "--download-size", "--json"]) == 0
    planned = json.loads(capsys.readouterr().out)["download"]
    assert planned == {"total_bytes": 21, "download_bytes": 0, "revision": revision}

    assert main(["models", "download", "tiny", *model_dir, "--quiet", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["revision"] == revision
    assert main(["models", "delete", "tiny", *model_dir]) != 0
    assert snapshot.is_dir()
    assert main(["models", "delete", "tiny", *model_dir, "--yes", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["deleted"] == "Systran/faster-whisper-tiny"
    assert not snapshot.exists()


def test_model_list_can_show_available_names_in_an_empty_cache(tmp_path, capsys):
    options = ["--model-dir", str(tmp_path), "--json"]
    assert main(["models", "list", *options]) == 0
    assert json.loads(capsys.readouterr().out) == {"models": []}
    assert main(["models", "list", "--available", *options]) == 0
    assert set(json.loads(capsys.readouterr().out)["available"]) == set(available_models())
