import json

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
    assert json.loads(capsys.readouterr().out)["models"][0]["name"] == "tiny"
    assert main(["models", "check", "tiny", *model_dir, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["cached"] is True
    assert main(["models", "download", "tiny", *model_dir, "--quiet", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["revision"] == revision
    assert main(["models", "delete", "tiny", *model_dir]) != 0
    assert snapshot.is_dir()
    assert main(["models", "delete", "tiny", *model_dir, "--yes", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["deleted"] == "Systran/faster-whisper-tiny"
    assert not snapshot.exists()
