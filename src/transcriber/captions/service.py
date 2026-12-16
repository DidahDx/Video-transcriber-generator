from urllib.parse import urlsplit

from transcriber.captions.constants import CAPTION_FORMAT_ERROR
from transcriber.captions.errors import CaptionUnavailable
from transcriber.captions.retrieval import caption_engine, retrieve_caption_cues
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import HTTP_SCHEMES, YOUTUBE_HOSTS
from transcriber.ingestion.locations import parse_remote_url, safe_url
from transcriber.ingestion.platform_links import clean_platform_link
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.validation import validate_transcript


def is_youtube_link(value: str) -> bool:
    if urlsplit(value).scheme not in HTTP_SCHEMES:
        return False
    return parse_remote_url(value).hostname.lower() in YOUTUBE_HOSTS


def youtube_caption_transcript(url, workdir, limits, language, feedback) -> Transcript:
    info, track, segments, checksum, extension = retrieve_caption_cues(
        clean_platform_link(url),
        workdir,
        limits,
        language,
        feedback,
    )
    duration = float(info.get("duration") or max(segment.end for segment in segments))
    if duration > limits.max_duration:
        from transcriber.diagnostics.messages import DURATION_LIMIT

        raise TranscriptionError(DURATION_LIMIT)
    source = {
        "type": "platform_url",
        "provider": "youtube",
        "id": str(info["id"]),
        "name": str(info["id"]),
        "title": info.get("title"),
        "location": safe_url(url),
        "sha256": None,
        "caption_sha256": checksum,
    }
    audio = {
        "duration_seconds": duration,
        "analysis_performed": False,
        "warnings": [],
        "duration_source": "video_metadata" if info.get("duration") else "caption_timeline_end",
    }
    generation = {
        "method": track.method,
        "audio_transcribed": False,
        "language": track.language,
        "timing_method": "platform_caption_cues",
        "caption_format": extension,
        "caption_sha256": checksum,
        "provider_model": None,
        "selection": "captions_requested",
        "caption_attempted": True,
    }
    transcript = Transcript(
        source, audio, caption_engine(), track.language, None, segments, generation=generation
    )
    try:
        validate_transcript(transcript)
    except TranscriptionError as error:
        raise CaptionUnavailable(CAPTION_FORMAT_ERROR) from error
    return transcript
