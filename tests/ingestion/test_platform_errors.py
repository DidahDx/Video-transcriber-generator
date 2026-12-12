import pytest
from yt_dlp.utils import DownloadError

from transcriber.errors import TranscriptionError
from transcriber.ingestion.platform import download_platform
from transcriber.ingestion.settings import InputLimits

YOUTUBE_TEST_URL = "https://www.youtube.com/watch?v=test-video"
TWITCH_TEST_URL = "https://www.twitch.tv/videos/123456"


class FailingDownloader:
    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def extract_info(self, *args, **kwargs):
        raise DownloadError("Failed to resolve server: https://example.com/?token=secret")


def test_platform_surfaces_dns_failure(monkeypatch, tmp_path, feedback):
    monkeypatch.setattr("transcriber.ingestion.platform.shutil.which", lambda name: f"/test/{name}")
    monkeypatch.setattr("transcriber.ingestion.platform.YoutubeDL", FailingDownloader)
    with pytest.raises(TranscriptionError) as caught:
        download_platform(YOUTUBE_TEST_URL, tmp_path, InputLimits(), feedback)
    assert caught.value.message.code == "DNS_FAILED"
    assert "token=secret" not in str(caught.value)


def test_youtube_without_runtime_fails_before_network(monkeypatch, tmp_path, feedback):
    monkeypatch.setattr("transcriber.ingestion.platform.shutil.which", lambda name: None)

    def unexpected_network(*args):
        pytest.fail("Downloader must not start when the required runtime is missing")

    monkeypatch.setattr("transcriber.ingestion.platform.YoutubeDL", unexpected_network)
    with pytest.raises(TranscriptionError) as caught:
        download_platform(YOUTUBE_TEST_URL, tmp_path, InputLimits(), feedback)
    assert caught.value.message.code == "JAVASCRIPT_UNAVAILABLE"


def test_twitch_does_not_require_javascript(monkeypatch, tmp_path, feedback):
    monkeypatch.setattr("transcriber.ingestion.platform.shutil.which", lambda name: None)
    monkeypatch.setattr("transcriber.ingestion.platform.YoutubeDL", FailingDownloader)
    with pytest.raises(TranscriptionError) as caught:
        download_platform(TWITCH_TEST_URL, tmp_path, InputLimits(), feedback)
    assert caught.value.message.code == "DNS_FAILED"
