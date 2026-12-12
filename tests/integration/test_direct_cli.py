import functools
import http.server
import json
import threading
import wave

import pytest

from transcriber.cli import main


@pytest.mark.integration
def test_real_http_media_download_to_cli_exports(tmp_path, capsys):
    source = tmp_path / "remote.wav"
    with wave.open(str(source), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\0\0" * 16000)

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(QuietHandler, directory=str(tmp_path))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/remote.wav?token=not-exported"
        args = [url, "-o", str(tmp_path / "results"), "--quiet", "--allow-private-network"]
        assert main(args) == 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    result = next((tmp_path / "results").glob("transcript_*_url_remote_audio-asr_r*.json"))
    data = json.loads(result.read_text())
    assert data["source"]["type"] == "direct_url"
    assert "token" not in data["source"]["location"]
    assert data["audio"]["duration_seconds"] == 1
    assert "Traceback" not in capsys.readouterr().err
