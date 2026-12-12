import json

from transcriber.captions.retrieval import retrieve_caption_cues
from transcriber.ingestion.models import Source
from transcriber.ingestion.settings import InputLimits

VIDEO_URL = "https://www.youtube.com/watch?v=test-id"
PROVIDED_URL = "https://www.youtube.com/api/timedtext?lang=en"
AUTOMATIC_URL = "https://www.youtube.com/api/timedtext?lang=en&kind=asr"


def test_unusable_provided_track_retries_automatic_track(monkeypatch, tmp_path, feedback):
    info = {
        "id": "test-id",
        "duration": 10,
        "subtitles": {"en": [{"ext": "json3", "url": PROVIDED_URL}]},
        "automatic_captions": {"en": [{"ext": "json3", "url": AUTOMATIC_URL}]},
    }
    attempted = []

    def download(url, workdir, limits, reporter):
        attempted.append(url)
        target = workdir / "captions.json3"
        start = 20_000 if url == PROVIDED_URL else 2_000
        data = {"events": [{"tStartMs": start, "dDurationMs": 500, "segs": [{"utf8": "Hello"}]}]}
        target.write_text(json.dumps(data), encoding="utf-8")
        return Source(target, "direct_url", "captions", url)

    monkeypatch.setattr("transcriber.captions.retrieval.video_caption_metadata", lambda *args: info)
    monkeypatch.setattr("transcriber.captions.retrieval.download_direct", download)
    _, track, cues, _, _ = retrieve_caption_cues(VIDEO_URL, tmp_path, InputLimits(), "en", feedback)

    assert attempted == [PROVIDED_URL, AUTOMATIC_URL]
    assert track.method == "youtube-auto-captions"
    assert [cue.start for cue in cues] == [2]
