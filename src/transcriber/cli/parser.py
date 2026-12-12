from __future__ import annotations

import argparse
import string
from pathlib import Path

from transcriber import __version__
from transcriber.alignment.constants import ALIGNMENT_LANGUAGE
from transcriber.cli.arguments import (
    add_feedback_arguments,
    add_input_arguments,
    add_output_arguments,
    add_recognition_arguments,
)
from transcriber.exporting.constants import FORMATS
from transcriber.transcription.constants import (
    DEFAULT_WINDOW_SECONDS,
    MIN_WINDOW_SECONDS,
    MODEL_COMMIT_LENGTH,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcribe audio/video or an online URL with original-timeline timestamps.",
        epilog=(
            "Models run locally. First use downloads weights. "
            "Use -- before paths starting with '-'. Saved results: verify-exports MANIFEST "
            "or reexport TRANSCRIPT."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "source", help="Local path, file:// URL, YouTube/Twitch link or direct media URL"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    add_output_arguments(parser)
    add_recognition_arguments(parser)
    add_input_arguments(parser)
    add_feedback_arguments(parser)
    return parser


def parse_arguments(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.model_revision is not None:
        if len(args.model_revision) != MODEL_COMMIT_LENGTH or any(
            character not in string.hexdigits for character in args.model_revision
        ):
            parser.error(f"--model-revision expects a {MODEL_COMMIT_LENGTH}-character commit hash")
        if args.youtube_captions or args.align_text:
            parser.error("--model-revision applies only when Whisper is used")
        if Path(args.model).is_dir():
            parser.error(
                "--model-revision applies to Hub models. Local directories are fingerprinted."
            )
        args.model_revision = args.model_revision.lower()
    if args.alignment_anchors and not args.align_text:
        parser.error("--alignment-anchors requires --align-text")
    if args.mixed_language and (
        args.language or args.youtube_captions or args.align or args.align_text
    ):
        parser.error("--mixed-language requires automatic language selection in audio recognition")
    if args.align or args.align_text:
        if args.youtube_captions:
            parser.error(
                "Forced alignment requires audio and cannot be used with --youtube-captions"
            )
        if args.language not in (None, ALIGNMENT_LANGUAGE):
            parser.error("The current forced aligner supports English (--language en)")
    if args.youtube_captions and args.direct_url:
        parser.error("--youtube-captions cannot be combined with --direct-url")
    if not MIN_WINDOW_SECONDS <= args.window_seconds <= DEFAULT_WINDOW_SECONDS:
        parser.error(
            f"--window-seconds must be between {MIN_WINDOW_SECONDS} and {DEFAULT_WINDOW_SECONDS}"
        )
    if args.youtube_captions and (args.start_seconds is not None or args.end_seconds is not None):
        parser.error("Audio clip ranges cannot be used with --youtube-captions")
    if args.end_seconds is not None and (args.start_seconds or 0) >= args.end_seconds:
        parser.error("--end-seconds must be greater than --start-seconds")
    args.formats = parse_formats(parser, args.formats)
    return args


def parse_formats(parser: argparse.ArgumentParser, value: str) -> list[str]:
    formats = list(dict.fromkeys(item.strip() for item in value.split(",")))
    if not formats or any(item not in FORMATS for item in formats):
        parser.error("--formats must contain one or more of txt,json,srt,vtt")
    return formats
