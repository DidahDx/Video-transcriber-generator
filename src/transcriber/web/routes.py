from __future__ import annotations

import json
from argparse import ArgumentTypeError
from dataclasses import asdict
from http import HTTPStatus
from typing import TYPE_CHECKING

from transcriber.cli.validation import model_revision, positive_number
from transcriber.ingestion.constants import MIB
from transcriber.providers import vault
from transcriber.transcription.model_download import model_download_size
from transcriber.transcription.model_inventory import assess_model, cached_models
from transcriber.web.constants import FILE_ROLES, MAX_REQUEST_BYTES
from transcriber.web.model_management import cache_directory, remove_model
from transcriber.web.page import client_config
from transcriber.web.playback import send_playback
from transcriber.web.registry import JobBusy
from transcriber.web.requests import JobRequest, RequestInvalid

if TYPE_CHECKING:
    from transcriber.web.server import Handler


def api(handler: Handler, method: str, parts: list[str], query: dict):
    if method == "GET" and parts == ["config"]:
        handler.reply(client_config(handler.server.token, handler.server.store))
        return
    if method == "POST" and parts == ["providers", "status"]:
        payload = json.loads(handler.rfile.read(handler.size(MAX_REQUEST_BYTES)))
        if not isinstance(payload, dict) or set(payload) != {"provider", "profile"} or query:
            raise RequestInvalid("Choose a provider and a profile name only.")
        handler.reply(vault.status(payload["provider"], payload["profile"]))
        return
    if parts and parts[0] == "models":
        model_action(handler, method, parts[1:], query)
        return
    if method == "POST" and parts == ["jobs"]:
        payload = json.loads(handler.rfile.read(handler.size(MAX_REQUEST_BYTES)))
        if not isinstance(payload, dict):
            raise RequestInvalid("A job request is required.")
        job = handler.server.store.create(JobRequest.from_payload(payload))
        handler.reply(job.summary(), HTTPStatus.CREATED)
        return
    job_action(handler, method, parts, query)


def model_action(handler: Handler, method: str, path: list[str], query: dict) -> None:
    store = handler.server.store
    cache = cache_directory(store.base, query.get("cache", [""])[0])
    if method == "GET" and not path:
        handler.reply({"models": cached_models(cache)})
    elif method == "GET" and path == ["check"]:
        name = query.get("name", [""])[0]
        result = assess_model(cache, name, query.get("device", ["cpu"])[0])
        if query.get("size") == ["1"]:
            value = query.get("revision", [""])[0]
            try:
                revision = model_revision(value) if value else None
            except ArgumentTypeError as exc:
                raise RequestInvalid(str(exc)) from exc
            result["download"] = asdict(model_download_size(cache, name, revision))
        handler.reply(result)
    elif method == "POST" and path == ["remove"]:
        payload = json.loads(handler.rfile.read(handler.size(MAX_REQUEST_BYTES)))
        if not isinstance(payload, dict) or not isinstance(payload.get("repository"), str):
            raise RequestInvalid("Select a downloaded model to delete.")
        remove_model(store, cache, payload["repository"])
        handler.reply({"models": cached_models(cache)})
    else:
        raise FileNotFoundError


def job_action(handler: Handler, method, parts, query):
    if len(parts) < 2 or parts[0] != "jobs":
        raise FileNotFoundError
    job = handler.server.store.jobs.get(parts[1])
    if job is None:
        raise FileNotFoundError
    path = parts[2:]
    if method == "GET" and not path:
        handler.reply(job.summary())
    elif method == "GET" and path == ["transcript"] and job.state == "completed":
        handler.send_path(job.preview)
    elif method == "GET" and path == ["audio"] and job.state == "completed":
        send_playback(handler, job.playback)
    elif method == "GET" and len(path) == 2 and path[0] == "files":
        target = job.files.get(path[1])
        if job.state != "completed" or target is None:
            raise FileNotFoundError
        handler.send_path(target)
    elif method == "POST" and path == ["start"]:
        try:
            handler.server.store.start(job)
        except JobBusy as exc:
            handler.reply(
                {"code": "JOB_BUSY", "message": str(exc), "active_job": exc.job.summary()},
                HTTPStatus.CONFLICT,
            )
        else:
            handler.reply(job.summary(), HTTPStatus.ACCEPTED)
    elif method == "POST" and path == ["cancel"]:
        job.cancel()
        handler.reply(job.summary())
    elif method == "PUT" and len(path) == 2 and path[0] == "inputs":
        limit = FILE_ROLES[job.request.operation].get(path[1])
        if limit is None:
            raise RequestInvalid("That input is unavailable for this job.")
        if path[1] == "media" and "max_download_mb" in job.request.options:
            try:
                requested = positive_number(str(job.request.options["max_download_mb"]))
            except ArgumentTypeError as exc:
                raise RequestInvalid("Enter a positive and finite input size limit.") from exc
            limit = int(min(limit / MIB, requested) * MIB)
        job.put_upload(path[1], query.get("name", [""])[0], handler.rfile, handler.size(limit))
        handler.reply(job.summary())
    else:
        raise FileNotFoundError
