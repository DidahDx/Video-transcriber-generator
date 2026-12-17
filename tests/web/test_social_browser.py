from tests.web.test_web import local_server


def test_social_link_cleanup_before_submission(browser, tmp_path):
    from playwright.sync_api import expect

    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.route("**/api/jobs", lambda route: route.fulfill(status=400, json={}))
        page.goto(server.origin)
        page.get_by_role("radio", name="Link", exact=True).check()
        field = page.get_by_label("Video or audio link")
        for host in (
            "instagram.com",
            "reddit.com",
            "twitter.com",
            "x.com",
            "linkedin.com",
            "snapchat.com",
            "pinterest.com",
            "douyin.com",
            "weibo.com",
            "bilibili.com",
        ):
            url = "https://" + host + "/example"
            field.fill(url + "?ref=private&tag=private#private")
            page.get_by_role("button", name="Clean link").click()
            expect(field).to_have_value(url)
        url = "https://www.facebook.com/watch/?v=123"
        field.fill(url + "&fbclid=private#private")
        with page.expect_request("**/api/jobs") as submitted:
            page.get_by_role("button", name="Transcribe", exact=True).click()
        assert submitted.value.post_data_json["source"] == url


SOCIAL_WORKER = """
import runpy, wave
from yt_dlp import YoutubeDL
from yt_dlp.extractor.common import InfoExtractor

def extract(self, url):
    assert self.ie_key() == "Instagram"
    assert url == "https://www.instagram.com/reel/demo/"
    return {"id":"demo", "title":"Example","ext":"wav","url":"https://cdn.invalid/test.wav"}

def save(self, info):
    with wave.open(self.prepare_filename(info), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(32000))

InfoExtractor.extract = extract
YoutubeDL.process_info = save
runpy.run_module("transcriber.web.worker", run_name="__main__")
"""


def test_public_video_web_job(browser, tmp_path, monkeypatch):
    import sys

    from playwright.sync_api import expect

    from transcriber.web import jobs
    from transcriber.web.process import capture_result

    def run(job, command, base):
        assert not any("private-tag" in arg for arg in command)
        worker = [sys.executable, "-I", "-c", SOCIAL_WORKER, *command[3:]]
        return capture_result(job, worker, base)

    monkeypatch.setattr(jobs, "capture_result", run)
    with local_server(tmp_path) as server, browser.new_context() as context:
        page = context.new_page()
        page.goto(server.origin)
        page.get_by_role("radio", name="Link", exact=True).check()
        field = page.get_by_label("Video or audio link")
        field.fill("https://instagram.com/reel/demo/?igsh=private-tag")
        page.get_by_role("button", name="Transcribe", exact=True).click()
        expect(page.locator("#job-title")).to_have_text("Transcript ready", timeout=12000)
        expect(page.locator("#transcribe-inputs")).to_be_enabled()
        assert list(tmp_path.rglob("*_instagram_demo_audio-asr_*.manifest"))
