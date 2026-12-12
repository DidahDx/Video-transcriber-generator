import ipaddress
import socket
import ssl
from urllib.parse import urlunsplit

import certifi
import urllib3

from transcriber.diagnostics.messages import NETWORK_BLOCKED, NETWORK_FAILED
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import (
    CONNECT_TIMEOUT_SECONDS,
    HTTP_USER_AGENT,
    READ_TIMEOUT_SECONDS,
)
from transcriber.ingestion.locations import parse_remote_url


def resolve_address(host: str, port: int, allow_private: bool) -> str:
    try:
        addresses = list(
            dict.fromkeys(
                item[4][0] for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            )
        )
    except socket.gaierror as exc:
        raise TranscriptionError(NETWORK_FAILED) from exc
    if not addresses:
        raise TranscriptionError(NETWORK_FAILED)
    if not allow_private and any(
        not ipaddress.ip_address(value).is_global or ipaddress.ip_address(value).is_multicast
        for value in addresses
    ):
        raise TranscriptionError(NETWORK_BLOCKED)
    return addresses[0]


def open_pinned_connection(url: str, allow_private: bool):
    """Connect to a validated IP; preserve HTTPS SNI and certificate hostname checks."""
    parsed = parse_remote_url(url)
    port = parsed.port or (
        urllib3.connection.HTTPSConnection.default_port
        if parsed.scheme == "https"
        else urllib3.connection.HTTPConnection.default_port
    )
    address = resolve_address(parsed.hostname, port, allow_private)
    options = {"host": address, "port": port}
    if parsed.scheme == "https":
        pool = urllib3.HTTPSConnectionPool(
            **options,
            server_hostname=parsed.hostname,
            assert_hostname=parsed.hostname,
            cert_reqs=ssl.CERT_REQUIRED,
            ca_certs=certifi.where(),
        )
    else:
        pool = urllib3.HTTPConnectionPool(**options)
    path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
    try:
        response = pool.request(
            "GET",
            path,
            headers={"Host": parsed.netloc, "User-Agent": HTTP_USER_AGENT},
            redirect=False,
            preload_content=False,
            retries=False,
            timeout=urllib3.Timeout(connect=CONNECT_TIMEOUT_SECONDS, read=READ_TIMEOUT_SECONDS),
        )
    except Exception:
        pool.close()
        raise
    return pool, response
