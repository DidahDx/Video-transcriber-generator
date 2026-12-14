import json

from tests.web.test_web import local_server
from transcriber.audio.waveform import WAVEFORM_BARS
from transcriber.exporting.verify import verify_bundle
from transcriber.exporting.writer import export_transcript
from transcriber.transcripts.serialization import transcript_to_dict
from transcriber.web.requests import JobRequest


def test_waveform_keeps_the_whole_track_when_the_player_resizes(
    browser, tmp_path, transcript, wav_file
):
    from playwright.sync_api import expect

    [original] = export_transcript(transcript, tmp_path, "audio", ["json"], overwrite=False)
    receipt = verify_bundle(original.with_suffix(".manifest"), ["json"])
    peaks = [0.0] * WAVEFORM_BARS
    peaks[0], peaks[WAVEFORM_BARS // 2], peaks[-1] = 1.0, 0.81, 0.64

    with (
        local_server(tmp_path) as server,
        browser.new_context(viewport={"width": 1280, "height": 900}) as context,
    ):
        job = server.store.create(JobRequest("transcribe", "file", "recording.wav"))
        job.result = {"receipt": receipt, "waveform": peaks}
        job.preview.write_text(json.dumps(transcript_to_dict(transcript)), encoding="utf-8")
        job.playback.write_bytes(wav_file.read_bytes())
        job.state = "completed"

        page = context.new_page()
        page.goto(f"{server.origin}/?job={job.id}")
        waveform = page.locator(".waveform-player .waveform")
        bars = waveform.locator("i")
        expect(bars.last).to_be_visible()
        desktop_count = bars.count()
        assert desktop_count > 40
        assert bars.first.evaluate("bar => bar.getBoundingClientRect().width") < 5

        page.set_viewport_size({"width": 375, "height": 800})
        page.wait_for_function(
            "count => document.querySelectorAll('.waveform-seek i').length < count",
            arg=desktop_count,
        )
        assert waveform.evaluate("track => track.scrollWidth === track.clientWidth")
        heights = bars.evaluate_all("bars => bars.map(bar => bar.style.getPropertyValue('--peak'))")
        assert heights[0] == "100%"
        assert "90%" in heights[1:-1]
        assert heights[-1] == "80%"

        slider = page.get_by_role("slider", name="Playback position")
        expect(slider).to_be_enabled()
        slider.press("ArrowRight")
        expect(slider).to_have_attribute("aria-valuetext", "00:03 of 00:03")
