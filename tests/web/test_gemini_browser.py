import sys

from tests.web.test_web import local_server
from transcriber.web import jobs
from transcriber.web.process import capture_result

# Replace only the native credential store and HTTPS transport inside the real child.
WORKER = """
import sys,runpy,json
from unittest.mock import Mock
from transcriber.providers import vault
from transcriber.providers.gemini import client
store=Mock()
store.exists.return_value=True
store.read.return_value=b"synthetic"
vault.native.backend=lambda:store
connection=Mock()
reply=connection.getresponse.return_value
reply.status=200
reply.read.return_value=json.dumps({"status":"completed","steps":[
    {"type":"model_output","content":[{"type":"text","text":"Welcome","annotations":[
        {"type":"word_info","text":"Welcome","start_offset":"1.1s","end_offset":"1.8s"}
    ]}]}]}).encode()
client.HTTPSConnection=lambda *a,**kw:connection
runpy.run_module("transcriber.web.worker",run_name="__main__")
"""


def test_gemini_browser_round_trip(browser, monkeypatch, tmp_path, wav_file):
    from playwright.sync_api import expect

    def run(job, command, base):
        return capture_result(job, [sys.executable, "-I", "-c", WORKER, *command[3:]], base)

    monkeypatch.setattr(jobs, "capture_result", run)
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin)
        expect(page.locator("#transcribe-inputs")).to_be_enabled()
        page.locator("#media").set_input_files(wav_file)
        page.locator("#provider").select_option("gemini")
        expect(page.locator("#gemini-options")).to_be_visible()
        page.get_by_role("button", name="Transcribe", exact=True).click()
        review = page.locator("#review-upload")
        expect(review).to_be_visible(timeout=12000)
        with context.expect_page() as next_page:
            review.click()
        consent = next_page.value
        expect(consent.locator("body")).to_contain_text("Estimated paid cost")
        consent.get_by_role("checkbox").check()
        consent.get_by_role("button", name="Send audio once").click()
        expect(consent.locator("body")).to_contain_text("Approved")
        expect(page.locator("#job-title")).to_have_text("Transcript ready", timeout=12000)
        expect(page.locator("#transcript-lines")).to_contain_text("Welcome")
        expect(page.locator("#result-meta")).to_contain_text("Gemini Transcribe 1")
        expect(page.locator("#transcribe-inputs")).to_be_enabled()
