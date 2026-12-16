from tests.web.test_web import local_server


def test_interrupted_startup_can_retry(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route("**/app.js", lambda route: route.abort())
        page.goto(server.origin)
        expect(page.locator("#page-status")).to_contain_text("could not load")
        page.unroute("**/app.js")
        page.get_by_role("link", name="Try again").click()
        expect(page.locator("#media")).to_be_enabled()
        expect(page.locator("#retry-page")).to_be_hidden()


def test_keyboard_recovery_for_link_and_status(browser, tmp_path):
    from playwright.sync_api import expect

    with (
        local_server(tmp_path) as server,
        browser.new_context(viewport={"width": 390, "height": 844}) as context,
    ):
        page = context.new_page()
        page.goto(server.origin + "/?job=expired")
        status = page.locator("#page-status")
        expect(status).to_have_css("background-color", "rgb(255, 246, 238)")
        expect(status).to_have_css("color", "rgb(30, 18, 13)")
        page.get_by_role("radio", name="Link", exact=True).check()
        page.locator("#transcribe .primary").press("Enter")
        field = page.locator("#url")
        expect(field).to_be_focused()
        expect(field).to_have_attribute("aria-invalid", "true")
        expect(field).to_have_attribute("aria-describedby", "form-error")
        expect(page.locator("#form-error")).to_be_in_viewport()
        field.fill("https://example.invalid/test.wav")
        expect(page.locator("#form-error")).to_be_hidden()


def test_first_screen_shows_primary_action_without_horizontal_scroll(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        for width, height in [(1366, 768), (768, 1024), (390, 844), (320, 658)]:
            page.set_viewport_size({"width": width, "height": height})
            page.goto(server.origin)
            button = page.locator("#transcribe .primary")
            expect(button).to_be_enabled()
            page.evaluate("document.fonts.ready")
            expect(button).to_be_in_viewport(ratio=1)
            assert page.evaluate("document.documentElement.scrollWidth") == width
            if width == 1366:
                formats = page.locator("#transcribe-formats").bounding_box()
                assert formats["y"] + formats["height"] <= button.bounding_box()["y"]
            if width <= 390 or width == 1366:
                assert page.locator("#transcribe-formats label").evaluate_all(
                    "labels => labels.every(label => label.offsetHeight <= 48)"
                )


def test_mobile_job_first_and_form_returns_after_stop(browser, tmp_path):
    from playwright.sync_api import expect

    from transcriber.web.requests import JobRequest

    with (
        local_server(tmp_path) as server,
        browser.new_context(viewport={"width": 320, "height": 658}) as context,
    ):
        page = context.new_page()
        job = server.store.create(JobRequest("transcribe", "file", "sample.wav"))
        job.state = "running"
        page.goto(f"{server.origin}/?job={job.id}")
        expect(page.locator("#cancel")).to_be_in_viewport(ratio=1)
        expect(page.locator("#transcribe")).to_be_hidden()
        job.state = "cancelled"
        expect(page.locator("#media")).to_be_enabled()
        expect(page.locator("#transcribe")).to_be_visible()
        expect(page.locator("#edit")).to_be_in_viewport()
        assert (
            page.locator("#preview-panel").bounding_box()["y"]
            < page.locator("#transcribe").bounding_box()["y"]
        )


def test_active_model_shortcut(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin)
        page.get_by_role("button", name="Change model").click()
        model = page.get_by_label("Recognition model", exact=True)
        expect(model).to_be_focused()
        model.fill("small")
        expect(page.locator("#selection")).to_contain_text("small")


def test_search_feedback_navigation_and_clear(browser, tmp_path, transcript, wav_file):
    from playwright.sync_api import expect

    from tests.web.test_current_transcript_browser import completed_job

    with local_server(tmp_path) as server, browser.new_context() as context:
        job, _ = completed_job(server, tmp_path, transcript, wav_file)
        page = context.new_page()
        page.goto(f"{server.origin}/?job={job.id}")
        search = page.locator("#transcript-search")
        search.fill("absent")
        expect(page.locator("#match-status")).to_contain_text("No matches")
        search.fill("o")
        expect(page.locator("#match-status")).to_have_text("Match 1 of 2")
        page.locator("#next-match").click()
        expect(page.locator(".selected-match")).to_contain_text("After a long silence")
        page.locator("#previous-match").click()
        expect(page.locator(".selected-match")).to_contain_text("Hello world")
        page.locator("#clear-search").click()
        expect(search).to_be_focused()
        expect(page.locator("#search-results")).to_be_hidden()
        expect(page.locator("#transcript-lines li")).to_have_count(2)
        expect(page.locator(".selected-match")).to_have_count(0, timeout=500)
