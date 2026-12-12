import socket

import pytest

from transcriber.errors import TranscriptionError
from transcriber.ingestion.network import resolve_address


@pytest.mark.parametrize(
    "address", ["127.0.0.1", "169.254.169.254", "10.1.2.3", "::1", "224.0.0.1"]
)
def test_private_and_special_destinations_are_blocked(monkeypatch, address):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", (address, 80))])
    with pytest.raises(TranscriptionError) as caught:
        resolve_address("media.example", 80, False)
    assert caught.value.message.code == "NETWORK_BLOCKED"


def test_any_private_dns_answer_blocks_hostname(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **k: [
            (0, 0, 0, "", ("8.8.8.8", 80)),
            (0, 0, 0, "", ("127.0.0.1", 80)),
        ],
    )
    with pytest.raises(TranscriptionError):
        resolve_address("mixed.example", 80, False)


def test_explicit_private_network_opt_in(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", ("127.0.0.1", 80))])
    assert resolve_address("localhost", 80, True) == "127.0.0.1"
