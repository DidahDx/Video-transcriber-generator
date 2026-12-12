from transcriber.captions.errors import CaptionUnavailable
from transcriber.captions.service import is_youtube_link, youtube_caption_transcript
from transcriber.diagnostics.messages import YOUTUBE_CAPTIONS_SOURCE, YOUTUBE_CAPTIONS_UNAVAILABLE
from transcriber.errors import TranscriptionError


def retrieve_requested_youtube_captions(args, workdir, limits, feedback):
    if not is_youtube_link(args.source):
        raise TranscriptionError(YOUTUBE_CAPTIONS_SOURCE)
    try:
        return youtube_caption_transcript(args.source, workdir, limits, args.language, feedback)
    except CaptionUnavailable as error:
        raise TranscriptionError(YOUTUBE_CAPTIONS_UNAVAILABLE) from error
