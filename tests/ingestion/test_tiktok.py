import json
import wave
from unittest.mock import Mock

import pytest
from yt_dlp import YoutubeDL
from yt_dlp.extractor.tiktok import TikTokIE

from transcriber.cli import main
from transcriber.errors import TranscriptionError
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits

VIDEO_ID = "1234567890123456789"
VIDEO_PATH = f"/@sample.user/video/{VIDEO_ID}"


@pytest.mark.parametrize(
    "link",
    [
        f"www.tiktok.com{VIDEO_PATH}",
        f"tiktok.com{VIDEO_PATH}",
        f"m.tiktok.com{VIDEO_PATH}",
        f"www.tiktok.com/share/video/{VIDEO_ID}/",
        "vm.tiktok.com/ZTest/",
        "vt.tiktok.com/ZTest/",
        "www.tiktok.com/t/ZTest/",
    ],
)
def test_tiktok_cli_uses_video_id_and_private_metadata(
    link, tmp_path, monkeypatch, wav_file, capsys
):
    with wave.open(str(wav_file), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(32000))

    def destination(url):
        assert "?" not in url and "#" not in url
        return f"https://www.tiktok.com{VIDEO_PATH}?_t=tracking"

    monkeypatch.setattr("transcriber.ingestion.platform_links.share_destination", destination)

    def extract(self, url, download):
        assert download
        assert "?" not in url and "#" not in url
        assert self.params["allowed_extractors"] == ["TikTok"]
        assert TikTokIE.suitable(url)
        return {"id": VIDEO_ID, "ext": "wav", "extractor_key": "TikTok"}

    monkeypatch.setattr(YoutubeDL, "extract_info", extract)
    monkeypatch.setattr(YoutubeDL, "prepare_filename", lambda self, info: str(wav_file))
    monkeypatch.setattr("transcriber.ingestion.platform.shutil.which", lambda name: None)
    url = f"https://{link}?share_token=private#fragment"
    assert main([url, "--quiet", "--output-dir", str(tmp_path)]) == 0, capsys.readouterr().err
    paths = list(tmp_path.glob(f"*_tiktok_{VIDEO_ID}_audio-asr_*"))
    assert {".txt", ".json", ".srt", ".vtt"} <= {path.suffix for path in paths}
    source = json.loads(next(path for path in paths if path.suffix == ".json").read_text())[
        "source"
    ]
    assert source["provider"] == "tiktok"
    assert source["id"] == VIDEO_ID
    assert source["location"].startswith("https://www.tiktok.com/")
    assert source["location"].rstrip("/").endswith(VIDEO_ID)


@pytest.mark.parametrize(
    "link",
    [
        "www.tiktok.com/@someone",
        "www.tiktok.com/@someone/live",
        "www.tiktok.com/tag/music",
        "www.tiktok.com/@someone/video/123extra",
        "vm.tiktok.com/a/b",
        "tiktok.com.example.org/t/abc",
    ],
)
def test_reject_non_video_tiktok_links_before_network(link, tmp_path, monkeypatch, feedback):
    monkeypatch.setattr(
        YoutubeDL, "extract_info", lambda *a, **kw: pytest.fail("unexpected download")
    )
    with pytest.raises(TranscriptionError) as caught:
        resolve_source("https://" + link, tmp_path, InputLimits(), feedback)
    assert caught.value.message.code == "SOURCE_UNSUPPORTED"


@pytest.mark.parametrize(
    "destination",
    ["https://www.tiktok.com/", "https://example.org/other", "http://127.0.0.1/video"],
)
def test_share_redirect_stays_on_tiktok_and_closes_connection(monkeypatch, destination):
    from transcriber.ingestion.platform_links import tiktok_video_link

    pool = Mock()
    response = Mock(status=302, headers={"Location": destination})
    connect = Mock(return_value=(pool, response))
    monkeypatch.setattr("transcriber.ingestion.platform_links.open_pinned_connection", connect)
    with pytest.raises(TranscriptionError) as error:
        tiktok_video_link("https://vt.tiktok.com/Zabc/?_t=private")
    assert error.value.message.code == "TIKTOK_SHARE_FAILED"
    connect.assert_called_once_with("https://vt.tiktok.com/Zabc/", False)
    response.close.assert_called_once()
    pool.close.assert_called_once()
