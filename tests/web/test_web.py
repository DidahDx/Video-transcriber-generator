import json
import re
from contextlib import contextmanager
from http.client import HTTPConnection
from threading import Thread

import pytest
from faster_whisper.utils import available_models

from transcriber.transcription.constants import DEFAULT_MODEL_CACHE
from transcriber.web.assets import StaticAssets
from transcriber.web.registry import JobStore
from transcriber.web.requests import JobRequest, RequestInvalid, option_arguments
from transcriber.web.server import Server


@contextmanager
def local_server(tmp_path):
    with Server(0, JobStore(tmp_path, tmp_path, tmp_path, False)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def request(server, method, path, headers=None, body=None):
    connection = HTTPConnection(*server.server_address, timeout=5)
    try:
        connection.request(method, path, body, headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()


def test_web_session_and_origin_are_required(tmp_path):
    with local_server(tmp_path) as server:
        status, headers, html = request(server, "GET", "/")
        assert status == 200
        assert b"<h1>Transcribe video <br><span>or audio</span></h1>" in html
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        assert request(server, "GET", "/api/config")[0] == 404
        config_status, config_headers, config = request(
            server, "GET", "/api/config", {"Cookie": cookie}
        )
        assert config_status == 200
        assert config_headers["Cache-Control"] == "no-store"
        settings = json.loads(config)
        assert set(settings["model_names"]) == set(available_models())
        options = settings["options"]
        assert options["model"] == "medium"
        assert options["reduce_rumble"] is False
        post_headers = {
            "Cookie": cookie,
            "Origin": server.origin,
            "X-Transcriber-Token": server.token,
        }
        body = '{"operation":"transcribe","mode":"file","options":{"formats":"srt"}}'
        assert request(server, "POST", "/api/jobs", {"Cookie": cookie}, body)[0] == 403
        assert (
            request(
                server, "POST", "/api/jobs", {**post_headers, "Origin": "https://example.com"}, body
            )[0]
            == 403
        )
        assert request(server, "POST", "/api/jobs", post_headers, body)[0] == 201


@pytest.mark.parametrize(
    ("route", "screen"), [("/", "start"), ("/saved", "saved"), ("/guide", "guide")]
)
def test_page_paints_requested_screen_with_bootstrap_on_first_response(tmp_path, route, screen):
    with local_server(tmp_path) as server:
        status, headers, html = request(server, "GET", route)
        assert status == 200
        assert headers["Content-Type"] == "text/html; charset=utf-8"
        assert headers["Cache-Control"] == "no-store"
        assert b'<meta name="description" content="' in html
        assert f'href="{route}" data-nav aria-current="page"'.encode() in html
        for name in ("start", "saved", "guide"):
            hidden = " hidden" if name != screen else ""
            assert f'<section id="{name}" class="surface"{hidden}>'.encode() in html
        tag = b'<script type="application/json" id="page-config">'
        data = html.split(tag, 1)[1].split(b"</script>", 1)[0]
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        config = request(server, "GET", "/api/config", {"Cookie": cookie})[2]
        assert json.loads(data) == json.loads(config)
        assert re.search(rb'src="/static/[a-f0-9]{64}/startup\.js"', html)


def test_web_static_assets_are_immutable_and_separate_from_session(tmp_path):
    with local_server(tmp_path) as server:
        _, _, html = request(server, "GET", "/")
        prefix = re.search(rb'href="(/static/[a-f0-9]{64})/styles\.css"', html)[1].decode()
        for filename, content_type in (
            ("styles.css", "text/css"),
            ("startup.js", "text/javascript"),
            ("app.js", "text/javascript"),
            ("settings.js", "text/javascript"),
            ("instrument-sans-400.woff2", "font/woff2"),
        ):
            status, headers, body = request(server, "GET", f"{prefix}/{filename}")
            assert status == 200 and body
            assert headers["Content-Type"].startswith(content_type)
            assert "immutable" in headers["Cache-Control"]
            assert "Set-Cookie" not in headers
        for path in ("/static/old/app.js", f"{prefix}/..%2Findex.html", f"{prefix}/index.html"):
            status, headers, _ = request(server, "GET", path)
            assert status == 404
            assert headers["Cache-Control"] == "no-store"


def test_static_version_changes_when_a_dependency_changes(tmp_path):
    script = tmp_path / "dependency.js"
    script.write_bytes(b"old")
    before = StaticAssets(tmp_path)
    script.write_bytes(b"new")
    after = StaticAssets(tmp_path)
    assert after.version != before.version
    assert before.get(before.version, script.name).content == b"old"
    with pytest.raises(FileNotFoundError):
        after.get(before.version, script.name)


def test_page_escapes_script_like_configuration_values():
    from transcriber.web.page import render_page

    config = {"media_root": "</script><script>alert(1)</script>"}
    html = render_page("start", config, "asset-version")
    assert b"</script><script>alert(1)</script>" not in html
    tag = b'<script type="application/json" id="page-config">'
    assert json.loads(html.split(tag, 1)[1].split(b"</script>", 1)[0]) == config


def test_web_output_path_and_private_network_are_scoped(tmp_path):
    with pytest.raises(RequestInvalid):
        option_arguments({"output_dir": "../outside"}, tmp_path, False)
    with pytest.raises(RequestInvalid):
        option_arguments({"allow_private_network": True}, tmp_path, False)
    assert option_arguments({"formats": "srt"}, tmp_path, False) == ["--formats=srt"]
    with pytest.raises(RequestInvalid):
        JobRequest.from_payload({"operation": "transcribe", "options": {"align_text": "/tmp/a"}})


def test_web_song_preset_passes_shared_cli_flag(tmp_path):
    from transcriber.cli.parser import parse_arguments
    from transcriber.cli.pipeline import recognition_settings

    payload = {
        "operation": "transcribe",
        "options": {
            "song": True,
            "reduce_rumble": True,
            "hotwords": "Kisumu",
            "song_silence_guard": True,
        },
    }
    job = JobRequest.from_payload(payload)
    args = parse_arguments([*option_arguments(job.options, tmp_path, False), "recording.wav"])
    settings = recognition_settings(args)
    assert settings.model == "medium"
    assert settings.song_silence_guard
    assert settings.hotwords == "Kisumu"
    assert settings.song and not settings.vad
    assert args.reduce_rumble


def test_playback_is_private_and_supports_seeking(tmp_path):
    with local_server(tmp_path) as server:
        _, headers, _ = request(server, "GET", "/")
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        job = server.store.create(JobRequest("transcribe", "file", ""))
        job.playback.write_bytes(b"0123456789")
        route = f"/api/jobs/{job.id}/audio"
        assert request(server, "GET", route, {"Cookie": cookie})[0] == 404
        job.state = "completed"
        assert job.summary()["has_playback"]
        assert request(server, "GET", route)[0] == 404

        status, headers, body = request(server, "GET", route, {"Cookie": cookie})
        assert (status, body) == (200, b"0123456789")
        assert headers["Accept-Ranges"] == "bytes"
        assert headers["Content-Type"] == "audio/wav"
        for value, expected in [
            ("bytes=2-4", (206, "bytes 2-4/10", b"234")),
            ("bytes=7-", (206, "bytes 7-9/10", b"789")),
            ("bytes=-3", (206, "bytes 7-9/10", b"789")),
            ("bytes=10-", (416, "bytes */10", b"")),
        ]:
            status, headers, body = request(
                server, "GET", route, {"Cookie": cookie, "Range": value}
            )
            assert (status, headers["Content-Range"], body) == expected


def test_model_inventory_and_removal_are_scoped_to_local_cache(tmp_path):
    cache = tmp_path / DEFAULT_MODEL_CACHE
    repo = cache / "models--Systran--faster-whisper-tiny"
    snapshot = repo / "snapshots" / ("a" * 40)
    snapshot.mkdir(parents=True)
    (snapshot / "model.bin").write_bytes(b"weights")
    (snapshot / "config.json").write_text("{}", encoding="utf-8")
    (snapshot / "tokenizer.json").write_text("{}", encoding="utf-8")
    (cache / "keep.txt").write_text("other files", encoding="utf-8")
    with local_server(tmp_path) as server:
        _, headers, _ = request(server, "GET", "/")
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        status, _, body = request(server, "GET", "/api/models", {"Cookie": cookie})
        assert status == 200
        [model] = json.loads(body)["models"]
        assert model["name"] == "tiny"
        assert model["size"] == 11
        status, _, body = request(server, "GET", "/api/models/check?name=tiny", {"Cookie": cookie})
        assert status == 200
        assert json.loads(body)["cached"]
        payload = json.dumps({"repository": model["repository"]})
        assert request(server, "POST", "/api/models/remove", {"Cookie": cookie}, payload)[0] == 403
        post = {"Cookie": cookie, "X-Transcriber-Token": server.token, "Origin": server.origin}
        job = server.store.create(JobRequest("transcribe", "file", ""))
        job.state = "running"
        assert request(server, "POST", "/api/models/remove", post, payload)[0] == 400
        job.state = "completed"
        assert request(server, "POST", "/api/models/remove?cache=..", post, payload)[0] == 400
        status, _, body = request(server, "POST", "/api/models/remove", post, payload)
        assert (status, json.loads(body)["models"]) == (200, [])
        assert not repo.exists()
        assert (cache / "keep.txt").is_file()


def test_auxiliary_jobs_are_evicted_before_a_completed_transcript(tmp_path, monkeypatch):
    from transcriber.web import registry

    monkeypatch.setattr(registry, "MAX_JOBS", 2)
    store = registry.JobStore(tmp_path, tmp_path, tmp_path, False)
    transcript = store.create(JobRequest("transcribe", "file", ""))
    transcript.state = "completed"
    other = store.create(JobRequest("verify", "file", ""))
    other.state = "completed"

    new = store.create(JobRequest("download-model", "file", "small"))

    assert list(store.jobs) == [transcript.id, new.id]
    assert transcript.directory.is_dir()
    assert not other.directory.exists()
