import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from transcriber.cli import main
from transcriber.exporting.constants import FORMATS
from transcriber.transcripts.constants import TIMESTAMP_ORIGIN
from transcriber.transcripts.provenance import METHOD_AUDIO

MAX_SMOKE_DURATION_SECONDS = 600
MAX_SMOKE_DOWNLOAD_MIB = 256
VOD_PATH = re.compile(r"/videos/([0-9]+)/?")
TWITCH_VOD_HOSTS = {"www.twitch.tv", "twitch.tv"}
EXPECTED_STAGES = (
    "inspecting",
    "downloaded",
    "decoding",
    "loading_model",
    "transcribing",
    "exporting",
    "completed",
)


@pytest.fixture
def twitch_vod(request):
    url = request.config.getoption("--twitch-vod")
    if not url:
        pytest.skip("Supply --twitch-vod with a short Twitch VOD containing speech.")
    parsed = urlsplit(url)
    match = VOD_PATH.fullmatch(parsed.path)
    if (
        parsed.scheme != "https"
        or parsed.netloc not in TWITCH_VOD_HOSTS
        or parsed.query
        or parsed.fragment
        or not match
    ):
        pytest.fail("Use a clean HTTPS Twitch link of the form https://www.twitch.tv/videos/ID.")
    return url, match.group(1)


def assert_download_and_inference(events):
    stages = [item.get("stage") for item in events]
    assert set(EXPECTED_STAGES) <= set(stages)
    indices = [stages.index(stage) for stage in EXPECTED_STAGES]
    assert indices == sorted(indices)
    assert "captions" not in stages
    downloaded = events[stages.index("downloaded")]
    assert downloaded["unit"] == "bytes"
    assert 0 < downloaded["completed"] == downloaded["total"]


def assert_vod_exports(paths, vod_id):
    assert {path.suffix.lstrip(".") for path in paths} == set(FORMATS)
    assert len({path.stem for path in paths}) == 1
    assert all(path.is_file() and path.stat().st_size > 0 for path in paths)
    payload = json.loads(next(path for path in paths if path.suffix == ".json").read_text())
    source = payload["source"]
    assert source["provider"] == "twitch"
    assert source["id"] in {vod_id, f"v{vod_id}"}
    assert f"_twitch_{source['id']}_audio-asr_" in paths[0].stem
    assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
    assert payload["generation"]["method"] == METHOD_AUDIO
    assert payload["generation"]["audio_transcribed"] is True
    assert payload["timestamp_origin"] == TIMESTAMP_ORIGIN
    assert payload["complete"] is True
    assert payload["text"].strip()
    assert any(
        0 <= word["start"] < word["end"] <= payload["audio"]["duration_seconds"]
        for segment in payload["segments"]
        for word in segment["words"]
    )


@pytest.mark.twitch_vod
def test_live_twitch_vod_download_to_timestamped_exports(twitch_vod, request, tmp_path, capsys):
    url, vod_id = twitch_vod
    work = tmp_path / "work"
    args = [
        url,
        "--model",
        request.config.getoption("--audio-test-model"),
        "--max-duration",
        str(MAX_SMOKE_DURATION_SECONDS),
        "--max-download-mb",
        str(MAX_SMOKE_DOWNLOAD_MIB),
        "--output-dir",
        str(tmp_path / "exports"),
        "--work-dir",
        str(work),
        "--progress",
        "json",
        "--error-format",
        "json",
    ]
    status = main(args)
    output = capsys.readouterr()

    assert status == 0, output.err
    assert_download_and_inference([json.loads(line) for line in output.err.splitlines()])
    assert_vod_exports([Path(line) for line in output.out.splitlines()], vod_id)
    assert work.is_dir() and not list(work.iterdir())
