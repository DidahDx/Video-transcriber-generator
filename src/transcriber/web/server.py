import json
import mimetypes
import secrets
import shutil
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from transcriber.errors import TranscriptionError
from transcriber.web.constants import (
    API,
    ASSETS,
    HOST,
    MAX_UPLOAD_BYTES,
    SOCKET_TIMEOUT_SECONDS,
    TOKEN_HEADER,
)
from transcriber.web.registry import JobStore
from transcriber.web.requests import RequestInvalid
from transcriber.web.routes import api

COOKIE = "transcriber_session"
PAGES = {"/", "/saved", "/guide"}
STATIC_SUFFIXES = frozenset({".css", ".js", ".woff2"})
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; media-src 'self' blob:; connect-src 'self'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, store: JobStore):
        super().__init__((HOST, port), Handler)
        self.store = store
        self.authority = f"{HOST}:{self.server_port}"
        self.origin = f"http://{self.authority}"
        self.token = secrets.token_urlsafe()


class Handler(BaseHTTPRequestHandler):
    server: Server

    def setup(self):
        super().setup()
        self.connection.settimeout(SOCKET_TIMEOUT_SECONDS)

    def log_message(self, format, *args):
        # Request paths can contain private source and file information.
        return

    def valid_request(self, mutate: bool = False) -> bool:
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if (
            host != self.server.authority
            or origin not in (None, self.server.origin)
            or self.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            return False
        if not mutate:
            return True
        supplied = self.headers.get(TOKEN_HEADER, "")
        return supplied.isascii() and secrets.compare_digest(supplied, self.server.token)

    def session(self) -> bool:
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        entry = cookies.get(COOKIE)
        return bool(
            entry
            and entry.value.isascii()
            and secrets.compare_digest(entry.value, self.server.token)
        )

    def headers_for(self, content_type: str, size: int, *, session=False, attachment=False):
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        if session:
            self.send_header(
                "Set-Cookie", f"{COOKIE}={self.server.token}; HttpOnly; SameSite=Strict; Path=/"
            )
        if attachment:
            self.send_header("Content-Disposition", "attachment")
        self.end_headers()

    def reply(self, payload: dict, status: int = HTTPStatus.OK):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.headers_for("application/json; charset=utf-8", len(data))
        self.wfile.write(data)

    def send_path(self, path: Path, *, session=False, attachment=False, template=False):
        if not path.is_file() or path.is_symlink():
            raise FileNotFoundError
        content = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if template:
            data = path.read_bytes().replace(
                b"__MAX_UPLOAD_LABEL__", f"{MAX_UPLOAD_BYTES / (1024**3):g} GiB".encode()
            )
            self.send_response(HTTPStatus.OK)
            self.headers_for(content, len(data), session=session)
            self.wfile.write(data)
            return
        with path.open("rb") as stream:
            self.send_response(HTTPStatus.OK)
            self.headers_for(content, path.stat().st_size, attachment=attachment)
            shutil.copyfileobj(stream, self.wfile)

    def size(self, limit: int) -> int:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RequestInvalid("The request size is invalid.") from exc
        if not 0 < length <= limit:
            raise RequestInvalid("The file is empty or exceeds the upload limit.")
        return length

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_PUT(self):
        self.dispatch("PUT")

    def dispatch(self, method: str):
        try:
            if not self.valid_request(method != "GET"):
                self.reply({"message": "Open the site using the local launcher address."}, 403)
                return
            parsed = urlsplit(self.path)
            parts = [unquote(item) for item in parsed.path.split("/")[1:]]
            if method == "GET" and parsed.path in PAGES:
                self.send_path(ASSETS / "index.html", session=True, template=True)
            elif method == "GET" and len(parts) == 2 and parts[0] == "static":
                filename = Path(parts[1])
                if filename.name != parts[1] or filename.suffix not in STATIC_SUFFIXES:
                    raise FileNotFoundError
                self.send_path(ASSETS / filename)
            elif parsed.path.startswith(f"{API}/") and self.session():
                api(self, method, parts[1:], parse_qs(parsed.query))
            else:
                raise FileNotFoundError
        except (BrokenPipeError, ConnectionResetError):
            return
        except FileNotFoundError:
            self.reply({"message": "This page or file was not found."}, 404)
        except TranscriptionError as exc:
            self.reply(
                {
                    "message": exc.message.summary,
                    "action": exc.message.action,
                    "code": exc.message.code,
                },
                400,
            )
        except (RequestInvalid, TimeoutError) as exc:
            self.reply({"message": str(exc) or "The local request timed out."}, 400)
        except (OSError, UnicodeError, ValueError, TypeError):
            self.reply({"message": "The local request could not be completed."}, 400)
