import json

import pytest

from tests.web.test_web import local_server
from transcriber.exporting.verify import verify_bundle
from transcriber.exporting.writer import export_transcript
from transcriber.transcripts.serialization import transcript_to_dict
from transcriber.web.requests import JobRequest


def completed_job(server, tmp_path, transcript, wav_file):
    [saved] = export_transcript(transcript, tmp_path, "audio", ["json"], overwrite=False)
    job = server.store.create(JobRequest("transcribe", "file", "recording.wav"))
    job.result = {
        "receipt": verify_bundle(saved.with_suffix(".manifest"), ["json"]),
        "waveform": [0.1, 1, 0.5],
    }
    job.preview.write_text(json.dumps(transcript_to_dict(transcript)), encoding="utf-8")
    job.playback.write_bytes(wav_file.read_bytes())
    job.state = "completed"
    return job, saved


@pytest.mark.parametrize("other_tab_running", [False, True])
def test_completed_transcript_survives_navigation_and_accidental_clear(
    browser, tmp_path, transcript, wav_file, other_tab_running
):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        job, saved = completed_job(server, tmp_path, transcript, wav_file)
        page = context.new_page()
        page.goto(f"{server.origin}/?job={job.id}")
        result = page.get_by_role("heading", name="Transcript ready")
        expect(page.get_by_text("Hello world.")).to_be_visible()
        slider = page.get_by_role("slider", name="Playback position")
        expect(slider).to_be_enabled()
        page.locator("#player audio").evaluate("audio => { audio.currentTime = 1.5; }")

        navigation = page.get_by_role("navigation", name="Main navigation")
        for name in ("Guide", "Verify and re-export"):
            navigation.get_by_role("link", name=name, exact=True).click()
        if other_tab_running:
            other = server.store.create(JobRequest("transcribe", "file", "other.wav"))
            other.state = "running"
        navigation.get_by_role("link", name="Transcribe", exact=True).click()
        expect(result).to_be_visible()
        expect(page.get_by_text("Hello world.")).to_be_visible()
        expect(slider).to_have_attribute("aria-valuetext", "00:01 of 00:03")
        expect(page.locator("#player audio")).to_have_count(1)

        page.get_by_role("radio", name="Link", exact=True).check()
        page.get_by_label("Video or audio link").fill("https://example.invalid/new.wav")
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.get_by_role("button", name="Transcribe", exact=True).click()
        expect(result).to_be_visible()

        clear = page.get_by_role("button", name="Clear current transcript")
        page.once("dialog", lambda dialog: dialog.dismiss())
        clear.click()
        expect(result).to_be_visible()
        page.once("dialog", lambda dialog: dialog.accept())
        clear.click()
        expect(result).to_be_hidden()
        expect(page.locator("#player audio")).to_have_count(0)
        page.reload()
        expect(result).to_be_hidden()
        assert saved.is_file()


def test_model_download_does_not_replace_current_transcript(
    browser, tmp_path, transcript, wav_file
):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        job, _ = completed_job(server, tmp_path, transcript, wav_file)
        page = context.new_page()
        page.route(
            "**/api/models/check?*",
            lambda route: route.fulfill(
                json={
                    "free_bytes": 1024,
                    "download": {"total_bytes": 128, "download_bytes": 128},
                }
            ),
        )
        page.route("**/api/jobs", lambda route: route.fulfill(json={"id": "model-download"}))
        page.route("**/api/jobs/model-download/start", lambda route: route.fulfill(json={}))
        page.route(
            "**/api/jobs/model-download",
            lambda route: route.fulfill(json={"state": "completed", "events": []}),
        )
        page.goto(f"{server.origin}/?job={job.id}")
        expect(page.get_by_text("Hello world.")).to_be_visible()
        page.locator("#model-manager > summary").click()
        page.get_by_label("Model to download").select_option("small")
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Check and download model").click()
        expect(page.get_by_text("Model ready.", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="Transcript ready")).to_be_visible()
        expect(page.locator("#player audio")).to_have_count(1)
        assert page.url.endswith(f"?job={job.id}")


def test_failed_restore_and_replacement_keep_previous_result(
    browser, tmp_path, transcript, wav_file
):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        job, _ = completed_job(server, tmp_path, transcript, wav_file)
        page = context.new_page()
        page.goto(f"{server.origin}/?job={job.id}")
        expect(page.get_by_text("Hello world.")).to_be_visible()
        page.route(f"**/api/jobs/{job.id}", lambda route: route.abort(), times=1)
        page.goto(server.origin)
        page.locator("#media").set_input_files(wav_file)
        submit = page.get_by_role("button", name="Transcribe", exact=True)
        prompts = []

        def confirm(dialog):
            prompts.append(dialog.message)
            dialog.accept()

        page.once("dialog", confirm)
        page.route(
            "**/api/jobs/*/start",
            lambda route: route.fulfill(status=400, json={"message": "Rejected"}),
        )
        submit.click()
        expect(page.get_by_text("Rejected", exact=True)).to_be_visible()
        assert len(prompts) == 1
        page.reload()
        expect(page.get_by_text("Hello world.")).to_be_visible()


def test_busy_download_can_be_stopped_without_losing_result(
    browser, tmp_path, transcript, wav_file
):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        previous, _ = completed_job(server, tmp_path, transcript, wav_file)
        page = context.new_page()
        page.goto(f"{server.origin}/?job={previous.id}")
        expect(page.get_by_text("Hello world.")).to_be_visible()
        download = server.store.create(JobRequest("download-model", "file", "small"))
        download.state = "running"
        page.locator("#media").set_input_files(wav_file)
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Transcribe", exact=True).click()
        stop = page.get_by_role("button", name="Stop model download")
        expect(stop).to_be_enabled()
        expect(page.get_by_text("Hello world.")).to_be_visible()
        with page.expect_response(f"**/api/jobs/{download.id}/cancel"):
            stop.click()
        assert download.state == "cancelling"
        download.state = "cancelled"
        expect(stop).to_be_hidden()
