"""One short-lived loopback review link for noninteractive jobs and web workers."""

import json
import secrets
import sys
import time
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

HOST = "127.0.0.1"
LIFETIME = 300
MAX_FORM_BYTES = 512


class ReviewHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def reply(self, content, status=200):
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review Gemini upload</title>
<style>body{{background:#fff6ef;color:#2d1008;font:18px/1.5 system-ui;
max-width:34em;margin:8vh auto;padding:1em;overflow-wrap:anywhere}}
button{{font:inherit;padding:.6em;margin:.6em 0;border-radius:.6em}}
button:last-child{{background:#2d1008;color:white}}</style>
<main><h1>Review Gemini upload</h1>{content}</main></html>""".encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(page)

    def valid(self):
        return (
            self.headers.get("Host") == self.server.authority
            and self.path == self.server.path
            and time.monotonic() < self.server.deadline
        )

    def do_GET(self):
        if not self.valid():
            return self.reply("Invalid or expired link.", 403)
        self.reply(f"""<p>{escape(self.server.description)}</p>
<form method="post"><input type="hidden" name="token" value="{self.server.token}">
<label><input type="checkbox" name="consent" required> I have permission to send this recording
and accept any Google charges for this request.</label><p>
<button name="action" value="cancel" formnovalidate>Cancel</button>
<button name="action" value="send">Send audio once</button></p></form>""")

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if (
            not self.valid()
            or self.headers.get("Origin") != "http://" + self.server.authority
            or not 0 < size <= MAX_FORM_BYTES
        ):
            return self.reply("Invalid request.", 403)
        data = parse_qs(self.rfile.read(size).decode("ascii", errors="replace"))
        if data.get("token") != [self.server.token] or not self.valid():
            return self.reply("Invalid request.", 403)
        self.server.approved = data.get("action") == ["send"] and data.get("consent") == ["on"]
        self.reply(
            "Approved. Return to the job."
            if self.server.approved
            else "Cancelled. No audio was sent."
        )


def review(description):
    with HTTPServer((HOST, 0), ReviewHandler) as server:
        server.authority = f"{HOST}:{server.server_port}"
        server.path = "/review/" + secrets.token_hex(24)
        server.token = secrets.token_hex(24)
        server.description = description
        server.approved = None
        server.deadline = time.monotonic() + LIFETIME
        server.timeout = 0.5
        url = f"http://{server.authority}{server.path}"
        print(
            json.dumps({"type": "approval", "url": url, "expires_in": LIFETIME}),
            file=sys.stderr,
            flush=True,
        )
        while server.approved is None and time.monotonic() < server.deadline:
            server.handle_request()
        return server.approved is True
