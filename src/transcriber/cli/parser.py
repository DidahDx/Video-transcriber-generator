from __future__ import annotations

import argparse

from transcriber import __version__
from transcriber.cli.arguments import (
    add_feedback_arguments,
    add_input_arguments,
    add_output_arguments,
    add_recognition_arguments,
)
from transcriber.exporting.constants import FORMATS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcribe audio/video or an online URL with original-timeline timestamps.",
        epilog=(
            "Models run locally. First use downloads weights. "
            "Use -- before paths starting with '-'."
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
    args.formats = list(dict.fromkeys(value.strip() for value in args.formats.split(",")))
    if not args.formats or any(value not in FORMATS for value in args.formats):
        parser.error("--formats must contain one or more of txt,json,srt,vtt")
    return args
