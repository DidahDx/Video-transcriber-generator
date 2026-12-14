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
