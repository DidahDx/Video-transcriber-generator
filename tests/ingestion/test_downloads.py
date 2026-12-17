from types import SimpleNamespace

import pytest

from transcriber.errors import TranscriptionError
from transcriber.ingestion.direct import download_direct
from transcriber.ingestion.platform_policy import validate_platform_info
from transcriber.ingestion.settings import InputLimits


class FakeResponse:
    def __init__(self, status=200, headers=None, blocks=()):
        self.status = status
        self.headers = headers or {}
        self.blocks = blocks

    def stream(self, *args, **kwargs):
        return iter(self.blocks)

    def close(self):
        pass


def test_unknown_length_stream_obeys_byte_limit(monkeypatch, tmp_path, feedback):
    response = FakeResponse(blocks=[b"a" * 8, b"b" * 8])
    pool = SimpleNamespace(close=lambda: None)
    monkeypatch.setattr(
        "transcriber.ingestion.direct.open_pinned_connection", lambda *a: (pool, response)
    )
    with pytest.raises(TranscriptionError) as caught:
        download_direct("https://example.com/a.wav", tmp_path, InputLimits(max_bytes=10), feedback)
    assert caught.value.message.code == "SIZE_LIMIT"


def test_redirect_destination_is_validated_again(monkeypatch, tmp_path, feedback):
    requested = []

    def open_connection(url, allow_private):
        requested.append(url)
        if len(requested) == 1:
            return SimpleNamespace(close=lambda: None), FakeResponse(
                302,
                {"Location": "http://127.0.0.1/secret.wav"},
            )
        from transcriber.diagnostics.messages import NETWORK_BLOCKED

        raise TranscriptionError(NETWORK_BLOCKED)

    monkeypatch.setattr("transcriber.ingestion.direct.open_pinned_connection", open_connection)
    with pytest.raises(TranscriptionError) as caught:
        download_direct("https://example.com/a.wav", tmp_path, InputLimits(), feedback)
    assert caught.value.message.code == "NETWORK_BLOCKED"
    assert requested[-1] == "http://127.0.0.1/secret.wav"


@pytest.mark.parametrize(
    "info,code",
    [
        ({"is_live": True}, "LIVE_UNSUPPORTED"),
        ({"_type": "playlist"}, "PLAYLIST_UNSUPPORTED"),
        ({"duration": 20000}, "DURATION_LIMIT"),
    ],
)
def test_platform_policy(info, code):
    with pytest.raises(TranscriptionError) as caught:
        validate_platform_info(info, InputLimits())
    assert caught.value.message.code == code


def test_only_clean_user_supplied_links(monkeypatch, tmp_path, feedback):
    from transcriber.ingestion.resolve import resolve_source

    sent = []

    def connect(url, allow_private):
        sent.append(url)
        return SimpleNamespace(close=lambda: None), FakeResponse(blocks=[b"data"])

    monkeypatch.setattr("transcriber.ingestion.direct.open_pinned_connection", connect)
    signed = "https://www.youtube.com/api/timedtext?lang=en&sig=a%2Fb"
    download_direct(signed, tmp_path, InputLimits(), feedback)
    url = "https://www.instagram.com/reel/abc/"
    resolve_source(url + "?igsh=private#tag", tmp_path, InputLimits(), feedback, direct=True)
    assert sent == [signed, url]
