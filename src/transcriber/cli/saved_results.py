import argparse
import json
from pathlib import Path

from transcriber.cli.arguments import add_output_arguments
from transcriber.cli.parser import parse_formats
from transcriber.diagnostics.messages import IO_FAILED
from transcriber.errors import TranscriptionError
from transcriber.exporting.naming import new_run, output_name
from transcriber.exporting.verify import verify_bundle
from transcriber.exporting.writer import export_transcript
from transcriber.transcripts.loading import load_transcript

VERIFY_COMMAND = "verify-exports"
REEXPORT_COMMAND = "reexport"
SAVED_RESULT_COMMANDS = (VERIFY_COMMAND, REEXPORT_COMMAND)


def reexport(path: Path, args) -> list[Path]:
    transcript = load_transcript(path)
    original = transcript.run
    run = new_run()
    name = output_name(run, transcript.source, args.name, transcript.generation["method"])
    transcript.run = {
        **run.metadata(name, args.name),
        "operation": "reexport",
        "original_run_id": original.get("id"),
        "original_export": path.name,
    }
    return export_transcript(transcript, args.output_dir, name, args.formats, args.overwrite)


def run_saved_result(command: str, argv: list[str]) -> int:
    from transcriber.cli.presentation import show_error

    parser = argparse.ArgumentParser(prog=f"transcribe {command}")
    parser.add_argument(
        "path",
        type=Path,
        help="Manifest path" if command == VERIFY_COMMAND else "Transcript JSON path",
    )
    parser.add_argument("--error-format", choices=("text", "json"), default="text")
    if command == REEXPORT_COMMAND:
        add_output_arguments(parser)
    else:
        parser.add_argument("--formats", help="Expected comma-separated export formats")
    args = parser.parse_args(argv)
    if args.formats is not None:
        args.formats = parse_formats(parser, args.formats)
    try:
        if command == VERIFY_COMMAND:
            receipt = verify_bundle(args.path, args.formats)
            print(
                json.dumps(
                    {"verified": True, "run_id": receipt.get("run_id"), "files": receipt["files"]}
                )
            )
        else:
            for path in reexport(args.path, args):
                print(path.resolve())
        return 0
    except TranscriptionError as error:
        return show_error(error.message, args.error_format)
    except OSError:
        return show_error(IO_FAILED, args.error_format)
