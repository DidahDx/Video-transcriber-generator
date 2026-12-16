from shutil import copytree

import pytest

from tests.web.test_web import local_server


def test_manage_models_can_request_small_when_medium_is_the_default(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route(
            "**/api/models/check?*",
            lambda route: route.fulfill(
                json={
                    "free_bytes": 10_000_000_000,
                    "cached": False,
                    "memory_ok": True,
                    "download": {
                        "total_bytes": 464 * 1024**2,
                        "download_bytes": 128 * 1024**2,
                        "revision": "a" * 40,
                    },
                },
            ),
        )
        jobs = []

        def capture_job(route):
            jobs.append(route.request.post_data_json)
            route.fulfill(status=400, json={"message": "Download test complete."})

        page.route("**/api/jobs", capture_job)
        page.goto(server.origin)
        recognition = page.get_by_label("Recognition model", exact=True)
        expect(recognition).to_have_attribute("placeholder", "medium")

        page.locator("#model-manager > summary").click()
        picker = page.get_by_label("Model to download")
        for model in ("tiny", "base", "small", "medium", "large-v2", "distil-small.en"):
            expect(picker.locator(f'option[value="{model}"]')).to_contain_text(model)
        picker.select_option("small")
        expect(page.locator("#selection")).to_contain_text("medium")
        expect(page.locator("#active-model")).to_contain_text("medium · Download required")
        expect(page.locator("#model-selected-size")).to_have_text(
            "Approximate model size 464.0 MiB."
        )
        action = page.get_by_role("button", name="Check and download model")
        prompts = []

        def decline(dialog):
            prompts.append(dialog.message)
            dialog.dismiss()

        page.once("dialog", decline)
        action.click()
        expect(page.locator("#model-manager-status")).to_contain_text("Model size 464.0 MiB.")
        expect(page.locator("#model-manager-status")).to_contain_text("128.0 MiB to download.")
        assert prompts == ["Download 128.0 MiB for small?"]
        assert jobs == []

        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_request("**/api/models/check?*") as preflight:
            with page.expect_request("**/api/jobs") as download:
                action.click()
        assert "name=small" in preflight.value.url and "size=1" in preflight.value.url
        assert download.value.post_data_json == {
            "operation": "download-model",
            "source": "small",
            "options": {"model": "small", "model_dir": "", "model_revision": "a" * 40},
        }
        expect(recognition).to_have_value("")


def test_use_downloaded_model_keeps_the_revision_needed_offline(browser, tmp_path, monkeypatch):
    from playwright.sync_api import expect

    from transcriber.transcription import model_download
    from transcriber.transcription.constants import DEFAULT_MODEL_CACHE
    from transcriber.transcription.model_source import resolve_model_source
    from transcriber.transcription.settings import RecognitionSettings

    monkeypatch.setattr(model_download.constants, "HF_HUB_OFFLINE", True)
    cache = tmp_path / DEFAULT_MODEL_CACHE
    revision = "a" * 40
    snapshot = cache / "models--Systran--faster-whisper-small" / "snapshots" / revision
    snapshot.mkdir(parents=True)
    for name in model_download.REQUIRED_CACHED_MODEL_FILES:
        (snapshot / name).write_text("fixture", encoding="utf-8")

    newer = "b" * 40
    copytree(snapshot, snapshot.parent / newer)
    incomplete = snapshot.parent / ("c" * 40)
    incomplete.mkdir()
    (incomplete / "model.bin").write_bytes(b"partial")
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin)
        page.locator("#settings > summary").click()
        page.locator("#setting-groups summary").filter(has_text="Language and model").click()
        page.get_by_label("Recognition model", exact=True).fill("small")
        page.locator("#setting-groups summary").filter(has_text="Advanced settings").click()
        page.get_by_label("Exact Hub revision").fill(revision)
        page.locator("#model-manager > summary").click()
        use = page.get_by_role("button", name="Use small", exact=True)
        use.click()
        model = page.get_by_label("Recognition model", exact=True)
        selected = page.get_by_label("Exact Hub revision")
        expect(model).to_have_value("small")
        expect(page.locator("#selection")).to_contain_text("small")
        expect(page.locator("#active-model")).to_contain_text("small · Downloaded")
        settings = RecognitionSettings(
            model=model.input_value(),
            model_dir=cache,
            model_revision=selected.input_value() or None,
        )
        assert resolve_model_source(settings).path == snapshot

        picker = page.get_by_label("Cached revision for small")
        expect(picker.locator("option")).to_have_count(2)
        picker.select_option(newer)
        use.click()
        expect(selected).to_have_value(newer)
        model.fill("medium")
        expect(selected).to_have_value("")


@pytest.mark.parametrize("failure", ["start", "poll"])
def test_model_download_can_be_stopped_after_status_error_and_navigation(
    browser, tmp_path, failure
):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        state = "running"
        first_poll = failure == "poll"

        def poll(route):
            nonlocal first_poll
            if first_poll:
                first_poll = False
                route.abort()
            else:
                route.fulfill(json={"state": state, "events": []})

        def stop(route):
            nonlocal state
            state = "cancelled"
            route.fulfill(json={"state": state})

        page.route(
            "**/api/models/check?*",
            lambda route: route.fulfill(
                json={"free_bytes": 1024, "download": {"total_bytes": 128, "download_bytes": 128}}
            ),
        )
        page.route("**/api/jobs", lambda route: route.fulfill(json={"id": "model-download"}))
        page.route(
            "**/api/jobs/model-download/start",
            lambda route: route.abort() if failure == "start" else route.fulfill(json={}),
        )
        page.route("**/api/jobs/model-download", poll)
        page.route("**/api/jobs/model-download/cancel", stop)

        page.goto(server.origin)
        page.locator("#model-manager > summary").click()
        page.get_by_label("Model to download").select_option("small")
        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_event("requestfailed") as failed:
            page.get_by_role("button", name="Check and download model").click()
        assert failed.value.url.endswith("/start" if failure == "start" else "/jobs/model-download")
        expect(page.get_by_role("button", name="Stop model download")).to_be_visible()
        expect(page.get_by_text("Downloading model…", exact=True)).to_be_visible()

        nav = page.get_by_role("navigation")
        nav.get_by_role("link", name="Guide").click()
        nav.get_by_role("link", name="Transcribe").click()
        page.get_by_role("button", name="Stop model download").click()
        expect(page.get_by_text("Model download stopped.", exact=True)).to_be_visible()


@pytest.mark.parametrize(("code", "attempts"), [(403, 1), (503, 4)])
def test_model_download_waits_for_manual_retry(browser, tmp_path, code, attempts):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.add_init_script("sessionStorage.setItem('transcriber.modelDownload', 'existing')")
        requests = []

        def status(route):
            requests.append(route.request.url)
            if len(requests) <= attempts:
                route.fulfill(status=code, json={"message": "Unavailable"})
            else:
                route.fulfill(json={"state": "completed", "events": []})

        page.route("**/api/jobs/existing", status)
        page.goto(server.origin)
        retry = page.get_by_role("button", name="Reconnect to download")
        expect(retry).to_be_visible(timeout=10000)
        assert len(requests) == attempts
        retry.click()
        expect(page.get_by_text("Model ready.", exact=True)).to_be_visible()
        expect(retry).to_be_hidden()
        expect(page.locator("#download-model")).to_be_enabled()
        assert len(requests) == attempts + 1
