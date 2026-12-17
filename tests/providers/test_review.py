from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from time import monotonic

import pytest

from transcriber.providers.gemini import review


@pytest.mark.parametrize("case", ["origin", "token", "expired", "unchecked", "cancel"])
def test_invalid_review_never_approves(case):
    with HTTPServer((review.HOST, 0), review.ReviewHandler) as server:
        server.authority = f"{review.HOST}:{server.server_port}"
        server.path = "/review/test"
        server.token = "expected"
        server.approved = None
        server.deadline = monotonic() + (-1 if case == "expired" else 10)
        server.timeout = 3
        thread = Thread(target=server.handle_request)
        thread.start()
        client = HTTPConnection(server.authority, timeout=3)
        try:
            origin = "https://example.invalid" if case == "origin" else "http://" + server.authority
            body = "token=wrong" if case == "token" else "token=expected"
            body += "&action=cancel" if case == "cancel" else "&action=send"
            if case != "unchecked":
                body += "&consent=on"
            client.request("POST", server.path, body, {"Origin": origin})
            response = client.getresponse()
            assert response.status == (200 if case in ("unchecked", "cancel") else 403)
            response.read()
        finally:
            client.close()
            thread.join()
        assert not server.approved
