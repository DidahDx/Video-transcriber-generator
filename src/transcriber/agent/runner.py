"""Run with the trusted project interpreter in isolated mode, once per request."""

import json

from transcriber.cli.bootstrap import prepare_runtime
from transcriber.cli.parser import build_parser, parse_arguments
from transcriber.cli.presentation import show_error
from transcriber.diagnostics.messages import (
    DEPENDENCY_MISSING,
    EXIT_CANCELLED,
    IO_FAILED,
    UNEXPECTED_FAILURE,
)
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MANIFEST_EXTENSION
from transcriber.exporting.verify import verify_bundle
from transcriber.feedback.reporter import ProgressReporter
from transcriber.ingestion.locations import local_path


def request():
    parser = build_parser()
    parser.prog = "python -I -m transcriber.agent"
    parser.description = "Transcribe locally by default. Overwrites and private networks disabled."
    parser.allow_abbrev = False
    parser.epilog = (
        "Local models must be cached. Gemini requires upload approval. "
        "Online media requires --online-source."
    )
    parser.add_argument("--online-source", action="store_true", help="Allow a public media URL")
    parser.set_defaults(progress="none", error_format="json")
    args = parse_arguments(parser=parser)
    if args.overwrite or args.allow_private_network:
        parser.error("The skill cannot overwrite files or enable private network access.")
    try:
        remote = local_path(args.source) is None
    except ValueError:
        parser.error("Invalid source address.")
    if not args.online_source and (args.youtube_captions or remote):
        parser.error("Online media requires authorization and --online-source.")
    args.review_in_browser = True
    return args


def receipt(result, formats):
    marker = result.paths[0].with_suffix(f".{MANIFEST_EXTENSION}")
    manifest = verify_bundle(marker, formats)
    quality = result.transcript.subtitle_quality or {}
    return {
        "verified": True,
        "manifest": str(marker.resolve()),
        "exports": [str(path.resolve()) for path in result.paths],
        "generation_method": manifest["generation_method"],
        "speech_outcome": manifest["speech_outcome"],
        "model_provenance": manifest["model_provenance"],
        "language": result.transcript.language,
        "warnings": result.transcript.warnings,
        "flagged_cues": quality.get("flagged_cue_count", 0),
    }


def main():
    try:
        args = request()
        with ProgressReporter("none" if args.quiet else args.progress) as progress:
            run_job = prepare_runtime()
            result = run_job(args, progress)
        print(json.dumps(receipt(result, args.formats)))
        return 0
    except KeyboardInterrupt:
        return EXIT_CANCELLED
    except TranscriptionError as exc:
        return show_error(exc.message, "json")
    except ImportError:
        return show_error(DEPENDENCY_MISSING, "json")
    except OSError:
        return show_error(IO_FAILED, "json")
    except Exception:
        return show_error(UNEXPECTED_FAILURE, "json")
