import json
import wave
from unittest.mock import Mock

import pytest
from yt_dlp import YoutubeDL
from yt_dlp.extractor.common import InfoExtractor

from transcriber.cli import main
from transcriber.errors import TranscriptionError
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits
from transcriber.web.requests import JobRequest

TRACKING = "utm_source=private&fbclid=private&igsh=private&si=private&unknown=private#private"


@pytest.mark.parametrize(
    ("provider", "extractor", "link", "expected"),
    [
        ("facebook", "Facebook", "facebook.com/watch/?v=123", "www.facebook.com/watch/?v=123"),
        ("facebook", "FacebookReel", "m.facebook.com/reel/123", "www.facebook.com/reel/123"),
        ("instagram", "Instagram", "instagram.com/reel/abc_1/", "www.instagram.com/reel/abc_1/"),
        (
            "reddit",
            "Reddit",
            "old.reddit.com/r/demo/comments/abc/slug/",
            "www.reddit.com/r/demo/comments/abc/",
        ),
        ("reddit", "Reddit", "redd.it/abc", "www.reddit.com/comments/abc/"),
        ("x", "Twitter", "twitter.com/demo/status/123", "x.com/demo/status/123"),
        ("x", "Twitter", "x.com/i/status/123/video/1", "x.com/i/status/123/video/1"),
        (
            "linkedin",
            "LinkedIn",
            "linkedin.com/posts/demo-123-abcd",
            "www.linkedin.com/posts/demo-123-abcd",
        ),
        (
            "snapchat",
            "SnapchatSpotlight",
            "snapchat.com/spotlight/abc",
            "www.snapchat.com/spotlight/abc",
        ),
        ("pinterest", "Pinterest", "pinterest.com/pin/123/", "www.pinterest.com/pin/123/"),
        ("douyin", "Douyin", "douyin.com/video/123", "www.douyin.com/video/123"),
        ("weibo", "Weibo", "weibo.com/123/abc", "weibo.com/123/abc"),
        (
            "bilibili",
            "BiliBili",
            "bilibili.com/video/BV123?p=2",
            "www.bilibili.com/video/BV123?p=2",
        ),
    ],
)
def test_social_cli_and_web(provider, extractor, link, expected, tmp_path, monkeypatch, capsys):
    original = "https://" + link + ("&" if "?" in link else "?") + TRACKING
    request = JobRequest.from_payload(
        {"operation": "transcribe", "mode": "link", "source": original}
    )
    assert request.source == "https://" + link
    calls = []

    def extract(self, url):
        calls.append((self.ie_key(), url))
        return {"id": "123", "title": "Speech", "ext": "wav", "url": "https://cdn.invalid/123.wav"}

    def save(self, info):
        with wave.open(self.prepare_filename(info), "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", ""))
            audio.writeframes(bytes(32000))

    # Exercise real yt-dlp extractor selection, replacing only extraction and file transfer.
    monkeypatch.setattr(InfoExtractor, "extract", extract)
    monkeypatch.setattr(YoutubeDL, "process_info", save)
    assert main([original, "--quiet", "-o", str(tmp_path)]) == 0, capsys.readouterr().err
    assert calls == [(extractor, "https://" + expected)]
    result = next(tmp_path.glob(f"*_{provider}_123_audio-asr_*.json"))
    assert "private" not in result.read_text()
    assert json.loads(result.read_text())["source"]["provider"] == provider


@pytest.mark.parametrize(
    "link",
    [
        "facebook.com/watch/?v=123&v=456",
        "facebook.com/watch/?v=abc",
        "x.com/user",
        "reddit.com/r/test",
        "instagram.com/stories/demo/123/",
        "instagram.com.evil.test/p/abc",
        "www.linkedin.com:9999/posts/demo-123-abcd",
        "pinterest.com/board/",
        "bilibili.com/video/BV123?p=bad",
    ],
)
def test_social_rejects_invalid_links_before_download(link, monkeypatch, tmp_path, feedback):
    monkeypatch.setattr(YoutubeDL, "extract_info", lambda *a, **kw: pytest.fail("network"))
    with pytest.raises(TranscriptionError):
        resolve_source("https://" + link, tmp_path, InputLimits(), feedback)


@pytest.mark.parametrize(
    "destination",
    [
        "https://127.0.0.1/share/r/abc/",
        "https://facebook.com.evil.test/reel/123",
        "https://instagram.com/reel/123",
        "https://facebook.com:8080/reel/123",
    ],
)
def test_share_redirect_cannot_leave_provider(destination, monkeypatch):
    from transcriber.ingestion.social_links import social_video_link

    share = Mock(return_value=destination)
    monkeypatch.setattr("transcriber.ingestion.social_links.share_destination", share)
    with pytest.raises(TranscriptionError):
        social_video_link("https://fb.watch/demo/?" + TRACKING, "facebook")
    assert share.call_count == 1
    assert share.call_args.args == ("https://fb.watch/demo/",)


def test_clean_each_share_redirect(monkeypatch):
    from transcriber.ingestion.social_links import social_video_link

    share = Mock(
        side_effect=[
            "https://www.facebook.com/share/v/abc/?" + TRACKING,
            "https://www.facebook.com/watch/?v=123&" + TRACKING,
        ]
    )
    monkeypatch.setattr("transcriber.ingestion.social_links.share_destination", share)
    clean = social_video_link("https://fb.watch/demo/?" + TRACKING, "facebook")
    assert clean == "https://www.facebook.com/watch/?v=123"
    assert [call.args[0] for call in share.call_args_list] == [
        "https://fb.watch/demo/",
        "https://www.facebook.com/share/v/abc/",
    ]
