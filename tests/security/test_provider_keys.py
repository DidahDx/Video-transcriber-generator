"""Use disposable credentials only. Never print the process environment."""

import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from transcriber.web.constants import RESULT_FILENAME
from transcriber.web.jobs import Job
from transcriber.web.page import client_config
from transcriber.web.process import capture_result
from transcriber.web.requests import JobRequest, RequestInvalid

PROVIDER_KEYS = (
    "ANTHROPIC_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "ELEVEN_API_KEY",
    "ELEVENLABS_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "GROQ_API_KEY",
    "OPENAI_API_KEY",
    "OPENAI_ADMIN_KEY",
)
CANARY = "synthetic-value-for-process-isolation"


@pytest.fixture
def provider_environment(monkeypatch):
    for name in PROVIDER_KEYS:
        monkeypatch.setenv(name, CANARY)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")


def test_worker_cannot_inherit_provider_keys(provider_environment, tmp_path):
    job = Job(JobRequest("transcribe", "file", ""), tmp_path, "test")
    probe = (
        "import json, os, sys; from pathlib import Path; "
        "flags = [bool(set(sys.argv[2:]) & os.environ.keys()), os.getenv('HF_HUB_OFFLINE')]; "
        "Path(sys.argv[1]).write_text(json.dumps(flags))"
    )
    command = [sys.executable, "-I", "-c", probe, RESULT_FILENAME, *PROVIDER_KEYS]
    status, flags = capture_result(job, command, tmp_path)
    assert status == 0
    assert flags == [False, "1"]


@pytest.mark.parametrize("module", ["transcriber", "transcriber.agent", "transcriber.web"])
def test_entry_points_drop_provider_keys_before_processing(module, provider_environment):
    probe = """
import os, runpy, sys
module, *names = sys.argv[1:]
sys.argv = [module, "--help"]
try:
    runpy.run_module(module, run_name="__main__")
except SystemExit as exc:
    if exc.code:
        raise
else:
    sys.exit(2)
sys.exit(int(bool(set(names) & os.environ.keys())))
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", probe, module, *PROVIDER_KEYS],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert CANARY not in result.stdout + result.stderr


def test_web_config_and_job_options_exclude_provider_keys(provider_environment, tmp_path):
    store = SimpleNamespace(
        active_transcription=lambda: None, allow_private=False, media_root=tmp_path
    )
    config = client_config("test-session", store)
    assert CANARY not in json.dumps(config)
    for field in ("api_key", "authorization", "provider_key"):
        assert field not in config["options"]
        with pytest.raises(RequestInvalid) as failure:
            JobRequest.from_payload({"operation": "transcribe", "options": {field: CANARY}})
        assert CANARY not in str(failure.value)


@pytest.mark.parametrize("arguments", [["sample.wav"], ["--web"]])
def test_setup_tools_never_receive_provider_keys(arguments, provider_environment, monkeypatch):
    import runpy
    from pathlib import Path

    launcher = Path(__file__).resolve().parents[2] / "start.py"
    entry = runpy.run_path(str(launcher))
    commands = []

    def check(command, *, env, **kwargs):
        assert not set(PROVIDER_KEYS).intersection(env)
        assert env["HF_HUB_OFFLINE"] == "1"
        commands.append(command[1])
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr("shutil.which", lambda _: "uv")
    monkeypatch.setattr(subprocess, "run", check)
    assert entry["main"](arguments) == 0
    assert commands == (["sync", "run"] if arguments == ["--web"] else ["run"])
