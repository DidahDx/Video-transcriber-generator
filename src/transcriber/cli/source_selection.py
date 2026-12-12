from transcriber.captions.errors import CaptionUnavailable
from transcriber.captions.service import is_youtube_link, youtube_caption_transcript


def preferred_youtube_transcript(args, workdir, limits, feedback):
    if args.audio_only or args.direct_url or not is_youtube_link(args.source):
        return None, None
    try:
        transcript = youtube_caption_transcript(
            args.source, workdir, limits, args.language, feedback
        )
        return transcript, None
    except CaptionUnavailable as error:
        feedback.update(
            "caption_fallback", "YouTube captions unavailable for retrieval; using audio ASR…"
        )
        return None, error.code
