import json
from contextlib import contextmanager
from threading import Event
from urllib.parse import parse_qs, urlsplit

from tests.web.test_web import local_server
from transcriber.web import jobs

PROGRESS_MESSAGE = "Transcribing audio windows"


@contextmanager
def paused_worker_server(tmp_path, monkeypatch):
    finish = Event()

    def capture_result(job, command, base):
        job.read_event(
            json.dumps(
                {
                    "type": "progress",
                    "stage": "transcribe",
                    "message": PROGRESS_MESSAGE,
                    "completed": 1,
                    "total": 5,
                }
            )
        )
        finish.wait(30)
        return 130, None

    monkeypatch.setattr(jobs, "capture_result", capture_result)
    with local_server(tmp_path) as server:
        try:
            yield server, finish
        finally:
            finish.set()
            server.store.close()


def navigate(page, name):
    page.get_by_role("navigation", name="Main navigation").get_by_role(
        "link", name=name, exact=True
    ).click()


def test_running_transcription_reconnects_after_navigation_and_can_be_stopped(
    browser, tmp_path, monkeypatch, wav_file
):
    from playwright.sync_api import expect

    with (
        paused_worker_server(tmp_path, monkeypatch) as (server, finish),
        browser.new_context() as context,
    ):
        page = context.new_page()
        page.goto(server.origin)
        page.locator("#media").set_input_files(wav_file)
        page.get_by_role("button", name="Transcribe", exact=True).click()
        expect(page.get_by_text(PROGRESS_MESSAGE, exact=True)).to_be_visible()
        job_address = page.url

        for name in ("Guide", "Verify and re-export", "Transcribe"):
            navigate(page, name)
        expect(page.get_by_text(PROGRESS_MESSAGE, exact=True)).to_be_visible()
        expect(page.get_by_role("progressbar", name="Current stage progress")).to_have_attribute(
            "value", "1"
        )
        expect(page.get_by_role("button", name="Stop", exact=True)).to_be_enabled()
        assert page.url == job_address

        navigate(page, "Guide")
        recovered = context.new_page()
        recovered.goto(server.origin)
        expect(recovered.get_by_text(PROGRESS_MESSAGE, exact=True)).to_be_visible()
        assert recovered.url == job_address
        recovered.get_by_role("button", name="Stop", exact=True).click()
        expect(recovered.get_by_text("Stopping the local worker…")).to_be_visible()
        finish.set()
        expect(recovered.get_by_role("heading", name="Job cancelled")).to_be_visible()

        navigate(page, "Transcribe")
        expect(page.get_by_role("heading", name="Job cancelled")).to_be_visible()
        page.get_by_role("button", name="Edit settings").click()
        page.reload()
        expect(page.get_by_role("button", name="Transcribe", exact=True)).to_be_enabled()
        expect(page.get_by_role("heading", name="Job cancelled")).to_be_hidden()


def test_busy_submission_shows_the_original_jobs_progress_and_stop(
    browser, tmp_path, monkeypatch, wav_file
):
    from playwright.sync_api import expect

    with (
        paused_worker_server(tmp_path, monkeypatch) as (server, _),
        browser.new_context() as context,
    ):
        stale = context.new_page()
        stale.goto(server.origin)

        original = context.new_page()
        original.goto(server.origin)
        original.locator("#media").set_input_files(wav_file)
        original.get_by_role("button", name="Transcribe", exact=True).click()
        expect(original.get_by_text(PROGRESS_MESSAGE, exact=True)).to_be_visible()
        job_id = parse_qs(urlsplit(original.url).query)["job"][0]

        stale.get_by_role("radio", name="Link", exact=True).check()
        stale.get_by_label("Video or audio link").fill("https://example.invalid/other.mp3")
        with stale.expect_response("**/api/jobs/*/start") as response:
            stale.get_by_role("button", name="Transcribe", exact=True).click()
        assert response.value.status == 409
        assert response.value.json()["active_job"]["id"] == job_id
        expect(stale.get_by_text(PROGRESS_MESSAGE, exact=True)).to_be_visible()
        expect(stale.get_by_text(wav_file.name, exact=True)).to_be_visible()
        expect(stale.get_by_role("button", name="Stop", exact=True)).to_be_enabled()
        assert stale.url == original.url
        assert sorted(job.state for job in server.store.jobs.values()) == ["cancelled", "running"]
