from __future__ import annotations

import sys

from transcriber.cli.bootstrap import prepare_runtime
from transcriber.cli.parser import parse_arguments
from transcriber.diagnostics.messages import (
    DEPENDENCY_MISSING,
    EXIT_CANCELLED,
    IO_FAILED,
    UNEXPECTED_FAILURE,
)
from transcriber.errors import TranscriptionError

MODELS_COMMAND = "models"


def main(argv: list[str] | None = None) -> int:
    from transcriber.cli import providers
    from transcriber.cli.saved_results import SAVED_RESULT_COMMANDS, run_saved_result

    if argv is None:
        from transcriber.credentials import discard_provider_keys

        discard_provider_keys()
        argv = sys.argv[1:]
    if argv and argv[0] == providers.COMMAND:
        return providers.run(argv[1:])
    if argv and argv[0] == MODELS_COMMAND:
        from transcriber.cli.model_commands import run_model_command

        return run_model_command(argv[1:])
    if argv and argv[0] in SAVED_RESULT_COMMANDS:
        return run_saved_result(argv[0], argv[1:])
    args = parse_arguments(argv)
    from transcriber.cli.presentation import show_error, show_result
    from transcriber.feedback.reporter import ProgressReporter
    from transcriber.providers.gemini.constants import PROVIDER

    try:
        mode = "none" if args.quiet else args.progress
        # Keep the one-time consent prompt clear of animated terminal redraws.
        if args.provider == PROVIDER and mode == "auto":
            mode = "plain"
        with ProgressReporter(mode) as reporter:
            reporter.update("starting", "Starting transcription. Press Ctrl+C to cancel.")
            run_job = prepare_runtime()
            result = run_job(args, reporter)
        show_result(result, reporter)
        return 0
    except KeyboardInterrupt:
        print(
            "Cancelled. Temporary media removed. Any existing output files were left in place.",
            file=sys.stderr,
        )
        return EXIT_CANCELLED
    except ImportError:
        return show_error(DEPENDENCY_MISSING, args.error_format)
    except TranscriptionError as exc:
        return show_error(exc.message, args.error_format)
    except OSError:
        return show_error(IO_FAILED, args.error_format)
    except Exception:
        return show_error(UNEXPECTED_FAILURE, args.error_format)
