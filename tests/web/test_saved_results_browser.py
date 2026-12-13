from pathlib import Path

import pytest

from tests.web.test_web import local_server
from transcriber.exporting.writer import export_transcript


@pytest.fixture
def saved_bundle(tmp_path, transcript):
    transcript.source.update(provider="local", id="saved-recording")
    files = export_transcript(
        transcript, tmp_path / "saved", "saved-recording", ["json", "txt"], overwrite=False
    )
    return [*files, files[0].with_suffix(".manifest")]


@pytest.mark.parametrize("include_companion", [True, False])
def test_saved_results_verifies_selected_bundle(browser, tmp_path, saved_bundle, include_companion):
    from playwright.sync_api import expect

    selected = saved_bundle if include_companion else saved_bundle[1:]
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin + "/saved")
        expect(page.get_by_text("Choose files from your Downloads", exact=False)).to_be_visible()
        page.get_by_label("Manifest and companion files").set_input_files(selected)
        for file in selected:
            expect(page.locator("#bundle-selection")).to_contain_text(file.name)
        page.get_by_role("button", name="Verify files").click()
        if include_companion:
            expect(page.get_by_role("heading", name="Bundle verified")).to_be_visible()
            expect(page.get_by_text("All listed files matched the manifest.")).to_be_visible()
        else:
            expect(page.locator("#error-data")).to_have_text("BUNDLE_INVALID")


def test_saved_results_downloads_reexport_with_original_timestamps(browser, tmp_path, saved_bundle):
    from playwright.sync_api import expect

    original = next(file for file in saved_bundle if file.suffix == ".json")
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin + "/saved")
        page.get_by_label("Transcript JSON").set_input_files(original)
        expect(page.locator("#saved-json-selection")).to_contain_text(original.name)
        formats = page.locator("#reexport-formats")
        for label in ("TXT", "JSON", "WebVTT"):
            formats.get_by_role("checkbox", name=label).uncheck()
        page.get_by_role("button", name="Re-export", exact=True).click()
        expect(page.get_by_role("heading", name="Transcript ready")).to_be_visible()
        expect(page.locator("#downloads a")).to_have_count(2)
        with page.expect_download() as export:
            page.get_by_role("link", name="SRT", exact=True).click()
        contents = Path(export.value.path()).read_text(encoding="utf-8")
        assert "00:00:01,000 --> 00:00:02,000\nHello world." in contents
        assert "01:00:01,000 --> 01:00:02,000\nAfter a long silence." in contents
