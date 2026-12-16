import pytest

from transcriber.errors import TranscriptionError
from transcriber.ingestion.locations import local_path, parse_remote_url, safe_url
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits


def test_local_paths_and_percent_encoded_file_urls(wav_file):
    assert local_path(str(wav_file)) == wav_file
    assert local_path(wav_file.as_uri()) == wav_file
    assert local_path(f"file://localhost{wav_file.as_posix().replace(' ', '%20')}") == wav_file


@pytest.mark.parametrize(
    "value",
    [
        "ftp://example.com/media.mp3",
        "https://user:secret@example.com/a.mp3",
        "https://example.com:bad/a.mp3",
        "https:///a.mp3",
        "https://example.com/\nsecret",
    ],
)
def test_bad_or_credential_bearing_urls_fail(value):
    with pytest.raises(TranscriptionError):
        parse_remote_url(value)


def test_exported_url_removes_tokens():
    assert (
        safe_url("https://example.com/audio.mp3?token=private#secret")
        == "https://example.com/audio.mp3"
    )


def test_platform_lookalike_is_not_allowed(tmp_path, feedback):
    with pytest.raises(TranscriptionError) as caught:
        resolve_source(
            "https://youtube.com.evil.example/watch?v=123", tmp_path, InputLimits(), feedback
        )
    assert caught.value.message.code == "SOURCE_UNSUPPORTED"


def test_local_input_size_limit(wav_file, tmp_path, feedback):
    with pytest.raises(TranscriptionError) as caught:
        resolve_source(str(wav_file), tmp_path, InputLimits(max_bytes=1), feedback)
    assert caught.value.message.code == "SIZE_LIMIT"


@pytest.mark.parametrize(
    ("original", "clean"),
    [
        (
            "https://www.youtube.com/watch?si=x&v=abc&t=12&utm_source=z#ref",
            "https://www.youtube.com/watch?v=abc&t=12",
        ),
        ("https://youtu.be/abc?si=private", "https://youtu.be/abc"),
        (
            "https://www.twitch.tv/videos/123?referrer=x&t=5s",
            "https://www.twitch.tv/videos/123?t=5s",
        ),
        ("https://vm.tiktok.com/Ztest/?_r=1&_t=tag#ref", "https://vm.tiktok.com/Ztest/"),
        (
            "https://cdn.example.org/video.mp4?sig=a%2Fb&token=xyz",
            "https://cdn.example.org/video.mp4?sig=a%2Fb&token=xyz",
        ),
    ],
)
def test_share_cleanup_keeps_video_identity_and_signed_media(original, clean):
    from transcriber.ingestion.platform_links import clean_platform_link
    from transcriber.web.requests import JobRequest

    assert clean_platform_link(original) == clean
    assert clean_platform_link(clean) == clean
    request = JobRequest.from_payload(
        {"operation": "transcribe", "mode": "link", "source": original}
    )
    assert request.source == clean
