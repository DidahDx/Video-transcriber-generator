import json
from unittest.mock import Mock

from tests.web.test_web import local_server, request
from transcriber.providers import vault

STATUS_PATH = "/api/providers/status"


def test_provider_status_requires_session_token_and_never_returns_a_key(tmp_path, monkeypatch):
    backend = Mock()
    backend.exists.return_value = True
    monkeypatch.setattr(vault.native, "backend", lambda: backend)
    with local_server(tmp_path) as server:
        _, headers, _ = request(server, "GET", "/")
        auth = {"Cookie": headers["Set-Cookie"].split(";", 1)[0], "Origin": server.origin}
        body = {"provider": "gemini", "profile": "default"}
        assert request(server, "POST", STATUS_PATH, auth, json.dumps(body))[0] == 403
        auth["X-Transcriber-Token"] = server.token
        assert request(server, "GET", STATUS_PATH, auth)[0] == 404
        for invalid in ({**body, "api_key": "synthetic"}, {**body, "profile": "../other"}):
            assert request(server, "POST", STATUS_PATH, auth, json.dumps(invalid))[0] == 400
        backend.exists.assert_not_called()
        status, headers, response = request(server, "POST", STATUS_PATH, auth, json.dumps(body))
        assert status == 200
        assert headers["Cache-Control"] == "no-store"
        assert json.loads(response) == {"provider": "gemini", "saved": True}
        backend.read.assert_not_called()


def test_provider_status_is_on_demand_and_separate_from_job_settings(
    browser, tmp_path, monkeypatch
):
    from playwright.sync_api import expect

    backend = Mock()
    backend.exists.side_effect = [False, True, RuntimeError("sensitive")]
    monkeypatch.setattr(vault.native, "backend", lambda: backend)
    with (
        local_server(tmp_path) as server,
        browser.new_context(viewport={"width": 360, "height": 780}) as context,
    ):
        page = context.new_page()
        page.goto(server.origin)
        expect(page.locator("#check-key")).to_be_enabled()
        page.locator("#settings > summary").click()
        page.locator("#provider-settings > summary").click()
        backend.exists.assert_not_called()
        page.get_by_role("button", name="Check saved status").click()
        status = page.locator("#key-status")
        expect(status).to_contain_text("No key saved")
        page.locator("#key-provider").select_option("groq")
        expect(status).to_be_empty()
        profile = page.get_by_label("Profile name")
        profile.fill("office")
        with page.expect_request("**" + STATUS_PATH) as sent:
            profile.press("Enter")
        assert sent.value.post_data_json == {"provider": "groq", "profile": "office"}
        expect(status).to_contain_text("Key saved locally")
        expect(page.locator("#key-command")).to_contain_text(
            "providers replace groq --profile office"
        )
        profile.press("Enter")
        expect(status).to_contain_text("Unlock")
        expect(status).not_to_contain_text("sensitive")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not server.store.jobs
        expect(page.get_by_role("button", name="Transcribe", exact=True)).to_be_enabled()
