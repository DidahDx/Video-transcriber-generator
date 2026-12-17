"""Send only prepared WAV bytes to the fixed Google endpoint. No redirects or retries."""

import base64
import json
from http.client import HTTPSConnection

from transcriber.errors import TranscriptionError
from transcriber.providers.gemini import constants as config


def payload(wav, language):
    transcription = {"mode": {"type": "verbatim", "timestamp_granularities": ["word"]}}
    if language:
        transcription["language_codes"] = [language]
    return {
        "model": config.MODEL,
        "store": False,
        "input": [
            {
                "type": "audio",
                "mime_type": "audio/wav",
                "data": base64.b64encode(wav).decode("ascii"),
            }
        ],
        "generation_config": {"transcription_config": transcription},
    }


def send(wav, language, key):
    try:
        return _post(json.dumps(payload(wav, language)).encode(), key)
    except TranscriptionError:
        raise
    except Exception:
        # Never propagate transport details, response bodies or authentication headers.
        pass
    raise TranscriptionError(config.REQUEST_FAILED)


def _post(body, key):
    connection = HTTPSConnection(config.HOST, timeout=config.TIMEOUT_SECONDS)
    try:
        connection.request(
            "POST",
            config.PATH,
            body=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            },
        )
        response = connection.getresponse()
        if response.status in (401, 403):
            raise TranscriptionError(config.AUTH_FAILED)
        if response.status == 429:
            raise TranscriptionError(config.QUOTA)
        if response.status != 200:
            raise TranscriptionError(config.REQUEST_FAILED)
        raw = response.read(config.MAX_RESPONSE_BYTES + 1)
        if len(raw) > config.MAX_RESPONSE_BYTES:
            raise TranscriptionError(config.BAD_RESPONSE)
        return json.loads(raw)
    finally:
        connection.close()
