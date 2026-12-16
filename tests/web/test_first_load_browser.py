import pytest

from tests.web.test_web import local_server


@pytest.mark.parametrize(
    ("route", "heading"),
    [("/", "Transcribe video or audio"), ("/saved", "Verify and re-export"), ("/guide", "Guide")],
)
def test_first_navigation_shows_correct_content_before_javascript(
    browser, tmp_path, route, heading
):
    with (
        local_server(tmp_path) as server,
        browser.new_context(java_script_enabled=False) as context,
    ):
        page = context.new_page()
        page.goto(server.origin + route)
        assert page.get_by_role("heading", name=heading, exact=True).is_visible()


def test_fresh_session_can_change_settings_and_submit_without_reloading(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route("**/api/config", lambda route: route.abort())
        page.goto(server.origin)
        transcribe = page.get_by_role("button", name="Transcribe", exact=True)
        expect(transcribe).to_be_enabled()
        page.get_by_role("radio", name="Link", exact=True).check()
        page.get_by_label("Video or audio link").fill("https://example.invalid/song.wav")
        page.get_by_role("radio", name="Song", exact=True).check()
        page.locator("#settings > summary").click()
        page.locator("#setting-groups summary").filter(has_text="Audio and timing").click()
        page.get_by_role("checkbox", name="Detect vocal sections").check()
        page.get_by_role("checkbox", name="Reduce invented lyrics during pauses").check()
        page.locator("#setting-groups summary").filter(has_text="Language and model").click()
        page.get_by_label("Recurring vocabulary").fill("Kisumu")
        with page.expect_request("**/api/jobs") as submitted:
            transcribe.click()
        options = submitted.value.post_data_json["options"]
        assert options["hotwords"] == "Kisumu"
        assert options["song_silence_guard"] is True

        expect(page.get_by_text("The offline vocal separation model is missing.")).to_be_visible()
        setup = page.get_by_role("link", name="Set up the vocal separator")
        expect(setup).to_have_attribute("href", "/guide#detect-vocal-sections")
        expect(transcribe).to_be_enabled()
        setup.click()
        expect(page.get_by_role("heading", name="Detect vocal sections in songs")).to_be_visible()


def test_stale_job_link_opens_an_interactive_form_on_first_navigation(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin + "/?job=expired-job")
        expect(page.get_by_text("This job is no longer available.", exact=False)).to_be_visible()
        expect(page.get_by_role("button", name="Transcribe", exact=True)).to_be_enabled()
        assert page.url == server.origin + "/"


def test_direct_media_checkbox_reaches_the_job_request(browser, tmp_path):
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route("**/api/jobs", lambda route: route.fulfill(status=400, json={}))
        page.goto(server.origin)
        page.get_by_role("radio", name="Link", exact=True).check()
        page.get_by_label("Video or audio link").fill("https://example.invalid/media")
        page.get_by_role("checkbox", name="Treat as a direct media download").check()
        with page.expect_request("**/api/jobs") as submitted:
            page.get_by_role("button", name="Transcribe", exact=True).click()
        assert submitted.value.post_data_json["options"]["direct_url"] is True


def test_tiktok_share_link_uses_audio_recognition(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route("**/api/jobs", lambda route: route.fulfill(status=400, json={}))
        page.goto(server.origin)
        page.get_by_role("radio", name="Link", exact=True).check()
        expect(page.locator("#link-source")).to_contain_text("TikTok")
        url = "https://vm.tiktok.com/ZTest/"
        field = page.get_by_label("Video or audio link")
        field.fill(url + "?_r=1&_t=private#ref")
        page.get_by_role("button", name="Clean link").click()
        expect(field).to_have_value(url)
        field.fill(url + "?utm_source=testing")
        expect(page.locator("#youtube-method")).to_be_hidden()
        with page.expect_request("**/api/jobs") as submitted:
            page.get_by_role("button", name="Transcribe", exact=True).click()
        payload = submitted.value.post_data_json
        assert payload["source"] == url
        assert payload["options"]["audio_only"] is True
        assert not payload["options"].get("youtube_captions")
