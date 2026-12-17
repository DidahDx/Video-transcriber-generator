import json
import os
import subprocess
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

from transcriber.agent.runner import receipt
from transcriber.errors import TranscriptionError

AGENT = [sys.executable, "-I", "-m", "transcriber.agent"]


def run_agent(directory, *args):
    return subprocess.run(
        [*AGENT, *args],
        cwd=directory,
        env={**os.environ, "HF_HUB_OFFLINE": "0"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=45,
    )


def test_verified_silent_job_outside_checkout(tmp_path):
    audio = tmp_path / "-voice sample.wav"
    with wave.open(str(audio), "wb") as stream:
        stream.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        stream.writeframes(bytes(32000))
    result = run_agent(tmp_path, "--formats", "json,srt", "--progress", "json", "--", audio.name)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["verified"] is True
    assert data["speech_outcome"]["reason"] == "digital_silence"
    assert data["model_provenance"] is None
    assert "segments" not in data
    assert any(json.loads(line)["type"] == "progress" for line in result.stderr.splitlines())
    marker = Path(data["manifest"])
    paths = [Path(name) for name in data["exports"]]
    assert paths == [marker.with_suffix(ext) for ext in (".json", ".srt")]
    assert all(path.is_file() for path in [marker, *paths])

    paths[1].write_text("changed", encoding="utf-8")
    with pytest.raises(TranscriptionError) as failure:
        receipt(SimpleNamespace(paths=paths), ["json", "srt"])
    assert failure.value.message.code == "BUNDLE_INVALID"


def test_missing_weights_do_not_download(wav_file, tmp_path):
    cache = tmp_path / "empty"
    result = run_agent(tmp_path, "--model-dir", cache, "--no-vad", wav_file)
    assert result.returncode != 0
    assert json.loads(result.stderr)["code"] == "MODEL_OFFLINE"
    assert not result.stdout
    assert not list(cache.rglob("*.bin"))


@pytest.mark.parametrize(
    "args",
    [
        ("https://example.org/sample.mp3",),
        ("--youtube-captions", "https://example.org/"),
        ("--online-source", "--allow-private-network", "https://example.org/"),
        ("--overwrite", "missing.wav"),
        ("--online", "https://example.org/"),
    ],
)
def test_unsafe_or_ambiguous_requests_fail_before_processing(tmp_path, args):
    result = run_agent(tmp_path, *args)
    assert result.returncode == 2
    assert not result.stdout
    assert not (tmp_path / "transcripts").exists()


def test_missing_file_reports_error_without_echoing_path(tmp_path):
    result = run_agent(tmp_path, "private name.wav")
    assert result.returncode != 0
    assert not result.stdout
    assert json.loads(result.stderr)["code"] == "FILE_NOT_FOUND"
    assert "private name" not in result.stderr
