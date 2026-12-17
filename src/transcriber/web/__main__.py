import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from transcriber.credentials import discard_provider_keys
from transcriber.web.constants import DEFAULT_MEDIA_ROOT, DEFAULT_PORT


def main(argv=None):
    if argv is None:
        discard_provider_keys()
    from transcriber.web.registry import JobStore
    from transcriber.web.server import Server

    parser = argparse.ArgumentParser(
        description="Serve the transcription website on this computer."
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--media-root", type=Path, default=DEFAULT_MEDIA_ROOT)
    parser.add_argument("--allow-private-network", action="store_true")
    args = parser.parse_args(argv)
    with TemporaryDirectory(prefix="video-transcriber-web-") as temporary:
        store = JobStore(
            Path(temporary), Path.cwd(), args.media_root.resolve(), args.allow_private_network
        )
        try:
            server = Server(args.port, store)
        except (OSError, OverflowError):
            parser.exit(
                1, "Could not open the loopback port. Try --port with another port number.\n"
            )
        with server:
            print(f"Open {server.origin} in your browser. Press Ctrl+C to stop.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
