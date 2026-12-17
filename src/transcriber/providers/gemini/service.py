import hashlib
import hmac
import io
import wave

from transcriber.audio.constants import PCM_CHANNELS, PCM_SAMPLE_WIDTH, SAMPLE_RATE
from transcriber.audio.range_statistics import report_selected_audio
from transcriber.audio.statistics import analysis_signal
from transcriber.diagnostics.messages import DECODE_FAILED
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MAX_SOURCE_NAME_LENGTH
from transcriber.exporting.naming import filename_component
from transcriber.providers import vault
from transcriber.providers.gemini import client
from transcriber.providers.gemini.approval import Plan, approve
from transcriber.providers.gemini.constants import MAX_SECONDS, MODEL, PROVIDER, TOO_LONG
from transcriber.providers.gemini.response import parse_response
from transcriber.transcription.constants import SILENT_AUDIO_WARNING
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.quality import quality_warnings
from transcriber.transcription.windows import selected_audio_range
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import METHOD_GEMINI
from transcriber.transcripts.validation import validate_transcript


def clip_bytes(stream, selected):
    if selected.seconds > MAX_SECONDS:
        raise TranscriptionError(TOO_LONG)
    stream.setpos(selected.start)
    frames = selected.end - selected.start
    pcm = stream.readframes(frames)
    if len(pcm) != frames * PCM_SAMPLE_WIDTH * PCM_CHANNELS:
        raise TranscriptionError(DECODE_FAILED)
    output = io.BytesIO()
    with wave.open(output, "wb") as target:
        target.setparams((PCM_CHANNELS, PCM_SAMPLE_WIDTH, SAMPLE_RATE, 0, "NONE", "NONE"))
        target.writeframes(pcm)
    return output.getvalue()


def recognize(wav, plan, progress, browser):
    if not vault.status(PROVIDER, plan.profile)["saved"]:
        raise TranscriptionError(vault.MISSING)
    progress.update("approval", "Waiting for permission to send audio to Google…")
    fingerprint = hashlib.sha256(vault.request_key(PROVIDER, plan.profile)).digest()
    approve(plan, browser=browser)
    key = vault.request_key(PROVIDER, plan.profile)
    if not hmac.compare_digest(fingerprint, hashlib.sha256(key).digest()):
        raise TranscriptionError(vault.UNAVAILABLE)
    progress.update("provider_upload", "Sending selected audio and waiting for Gemini…")
    response = client.send(wav, plan.language, key)
    progress.update("timing", "Checking Gemini word timestamps…")
    return parse_response(response, plan.start, plan.seconds)


def transcribe(path, source, audio, settings, progress, profile, *, browser):
    with open_prepared_audio(path) as stream:
        selected = selected_audio_range(stream.getnframes(), settings)
        if selected.seconds > MAX_SECONDS:
            raise TranscriptionError(TOO_LONG)
        if selected.start or settings.end_seconds is not None:
            audio = report_selected_audio(stream, audio, selected.start, selected.end)
        silent = analysis_signal(audio)["digitally_silent"]
        wav = None if silent else clip_bytes(stream, selected)
    offset = selected.start / SAMPLE_RATE
    if silent:
        segments, languages = [], []
        warnings = [*audio["warnings"], SILENT_AUDIO_WARNING]
    else:
        plan = Plan(
            profile,
            filename_component(source["id"], MAX_SOURCE_NAME_LENGTH),
            offset,
            selected.seconds,
            len(wav),
            settings.language,
        )
        segments, languages = recognize(wav, plan, progress, browser)
        warnings = quality_warnings(audio, segments, vad_removed_all=False)
    engine = {
        "name": PROVIDER,
        "model": MODEL,
        "languages": languages,
        "inference_skipped": silent,
        "model_provenance": None
        if silent
        else {"kind": "hosted", "provider": PROVIDER, "model": MODEL, "revision": None},
        "start_seconds": offset,
        "end_seconds": selected.end / SAMPLE_RATE,
    }
    generation = {
        "method": METHOD_GEMINI,
        "audio_transcribed": not silent,
        "audio_uploaded": not silent,
        "estimated_cost_usd": 0 if silent else plan.estimated_usd,
    }
    result = Transcript(
        source,
        audio,
        engine,
        next(iter(languages), settings.language or "und"),
        None,
        segments,
        warnings,
        generation=generation,
    )
    validate_transcript(result)
    return result
