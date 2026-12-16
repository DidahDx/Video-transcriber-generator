import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from transcriber.cli.arguments import add_feedback_arguments
from transcriber.cli.validation import model_revision
from transcriber.diagnostics.messages import (
    DEPENDENCY_MISSING,
    EXIT_CANCELLED,
    EXIT_USAGE,
    IO_FAILED,
)
from transcriber.errors import TranscriptionError
from transcriber.transcription.constants import (
    DEFAULT_DEVICE,
    DEFAULT_MODEL_CACHE,
    SUPPORTED_DEVICES,
)


def build_model_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="transcribe models", description="Manage local Whisper model downloads."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("list", help="List cached or available models")
    inventory.add_argument("--available", action="store_true", help="List built-in download names")
    check = commands.add_parser("check", help="Check local disk, memory and device")
    download = commands.add_parser("download", help="Cache a model without transcribing media")
    delete = commands.add_parser("delete", help="Delete the cached revisions of one model")
    for command in (inventory, check, download, delete):
        command.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_CACHE)
        command.add_argument("--json", action="store_true", help="Print structured results")
    for command in (check, download, delete):
        command.add_argument("model", help="Whisper name or Hugging Face model ID")
    for command in (inventory, check, delete):
        command.add_argument("--error-format", choices=("text", "json"), default="text")
    check.add_argument("--device", choices=SUPPORTED_DEVICES, default=DEFAULT_DEVICE)
    check.add_argument(
        "--download-size", action="store_true", help="Check file sizes without downloading"
    )
    check.add_argument(
        "--model-revision", type=model_revision, help="Exact Hub commit for size check"
    )
    download.add_argument("--model-revision", type=model_revision, help="Exact Hub commit")
    add_feedback_arguments(download)
    delete.add_argument("--yes", action="store_true", help="Confirm deletion without prompting")
    return parser


def run_model_command(argv: list[str]) -> int:
    args = build_model_parser().parse_args(argv)
    from transcriber.cli.presentation import show_error

    try:
        if args.command == "delete" and not confirm_deletion(args):
            print("Deletion cancelled. Use --yes to confirm in a script.", file=sys.stderr)
            return EXIT_USAGE
        result = model_command_result(args)
        if args.json:
            print(json.dumps(result))
        else:
            show_model_result(args.command, result)
        return 0
    except KeyboardInterrupt:
        return EXIT_CANCELLED
    except ImportError:
        return show_error(DEPENDENCY_MISSING, args.error_format)
    except TranscriptionError as exc:
        return show_error(exc.message, args.error_format)
    except OSError:
        return show_error(IO_FAILED, args.error_format)


def confirm_deletion(args) -> bool:
    if args.yes:
        return True
    if not sys.stdin.isatty():
        return False
    print(
        f"Delete cached revisions of {args.model!r} from {str(args.model_dir)!r}? [y/N] ",
        file=sys.stderr,
        end="",
        flush=True,
    )
    return sys.stdin.readline().strip().lower() in {"y", "yes"}


def model_command_result(args) -> dict:
    if args.command == "download":
        return download_selected_model(args)

    from transcriber.transcription.model_inventory import (
        assess_model,
        available_model_names,
        cached_models,
        delete_cached_model,
    )

    if args.command == "list":
        if args.available:
            return {"available": available_model_names()}
        return {"models": cached_models(args.model_dir)}
    if args.command == "check":
        result = {"model": args.model, **assess_model(args.model_dir, args.model, args.device)}
        if args.download_size:
            from transcriber.transcription.model_download import model_download_size

            result["download"] = asdict(
                model_download_size(args.model_dir, args.model, args.model_revision)
            )
        return result
    return {"deleted": delete_cached_model(args.model_dir, args.model)}


def download_selected_model(args) -> dict:
    from transcriber.cli.bootstrap import prepare_runtime
    from transcriber.feedback.reporter import ProgressReporter

    prepare_runtime()
    from transcriber.transcription.model_source import prefetch_model
    from transcriber.transcription.settings import RecognitionSettings

    settings = RecognitionSettings(
        model=args.model, model_dir=args.model_dir, model_revision=args.model_revision
    )
    with ProgressReporter("none" if args.quiet else args.progress) as reporter:
        source = prefetch_model(settings, reporter)
    return {"model": args.model, "path": str(source.path.resolve()), **source.provenance}


def show_model_result(command: str, result: dict) -> None:
    from transcriber.feedback.rates import format_bytes

    if "available" in result:
        print(*result["available"], sep="\n")
    elif command == "list":
        for model in result["models"]:
            print(f"{model['name']}  {format_bytes(model['size'])}  {model['repository']}")
            for revision in model["revisions"]:
                print(f"  {revision}")
        if not result["models"]:
            print("No models downloaded in this cache.")
    elif command == "check":
        print(f"{result['model']}: {format_bytes(result['free_bytes'])} free in the model cache")
        if result["cached"]:
            print("A revision is cached.")
        if "download" in result:
            planned = result["download"]
            for label, key in (("Model size", "total_bytes"), ("Files to fetch", "download_bytes")):
                amount = planned[key]
                print(f"{label}: {format_bytes(amount) if amount is not None else 'unavailable'}")
        elif result["estimated_size"] is not None:
            print(f"Approximate download size: {format_bytes(result['estimated_size'])}")
        if result["memory_bytes"] is not None:
            print(f"System memory: {format_bytes(result['memory_bytes'])}")
        for key, message in (
            ("disk_ok", "The estimated download may need more disk space."),
            ("memory_ok", "This model may need more system memory."),
            ("cuda_available", "CUDA is unavailable. Choose CPU or Auto."),
        ):
            if result[key] is False:
                print(message)
    elif command == "delete":
        print(f"Deleted {result['deleted']} from the model cache.")
    else:
        print(result["path"])
