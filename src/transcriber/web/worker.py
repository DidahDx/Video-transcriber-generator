"""Run one local web job in a separate process."""

import argparse
import json
from pathlib import Path

from transcriber.cli.bootstrap import prepare_runtime
from transcriber.cli.parser import build_parser, parse_arguments, parse_formats
from transcriber.cli.saved_results import reexport
from transcriber.diagnostics.messages import IO_FAILED, UNEXPECTED_FAILURE
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MANIFEST_EXTENSION
from transcriber.exporting.verify import verify_bundle
from transcriber.feedback.reporter import ProgressReporter
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.loading import load_transcript
from transcriber.transcripts.serialization import transcript_to_dict
from transcriber.web.constants import PLAYBACK_FILENAME, PROGRESS_UPDATE_SECONDS, RESULT_FILENAME
from transcriber.web.playback import playback_peaks, retain_playback
from transcriber.web.requests import RequestInvalid, WorkerParser


def saved_result(mode, args, reporter):
    source, *options = args
    parser = WorkerParser()
    parser.add_argument("--formats")
    if mode == "reexport":
        from transcriber.cli.arguments import add_output_arguments

        parser = WorkerParser()
        add_output_arguments(parser)
    settings = parser.parse_args(options)
    if settings.formats is not None:
        settings.formats = parse_formats(parser, settings.formats)
    reporter.update("verifying" if mode == "verify" else "exporting", "Checking saved files…")
    if mode == "verify":
        return [], None, verify_bundle(Path(source), settings.formats)
    paths = reexport(Path(source), settings)
    return paths, load_transcript(Path(source)), None


def run(mode, preview, args, reporter):
    if mode == "download-model":
        return download_model(args, reporter)
    playback = preview.with_name(PLAYBACK_FILENAME)
    if mode == "transcribe":
        args = parse_arguments(args, parser=build_parser(parser_class=WorkerParser))
        args.review_in_browser = True
        result = prepare_runtime()(
            args,
            reporter,
            on_prepared_audio=lambda path: retain_playback(path, playback),
        )
        paths, transcript, receipt = result.paths, result.transcript, None
    else:
        paths, transcript, receipt = saved_result(mode, args, reporter)
    if not paths:
        return {"verification": receipt}
    reporter.update("verifying", "Verifying the export bundle…")
    marker = paths[0].with_suffix(f".{MANIFEST_EXTENSION}")
    receipt = verify_bundle(marker, [path.suffix[1:] for path in paths])
    preview.write_text(
        json.dumps(transcript_to_dict(transcript), ensure_ascii=False), encoding="utf-8"
    )
    return {
        "receipt": receipt,
        "files": [str(path.resolve()) for path in [*paths, marker]],
        "warnings": transcript.warnings,
        "subtitle_quality": transcript.subtitle_quality,
        "waveform": playback_peaks(playback),
    }


def download_model(args, reporter):
    from transcriber.cli.arguments import add_model_arguments

    parser = WorkerParser()
    add_model_arguments(parser)
    options = parser.parse_args(args)
    prepare_runtime()
    from transcriber.transcription.model_source import prefetch_model

    settings = RecognitionSettings(
        model=options.model, model_dir=options.model_dir, model_revision=options.model_revision
    )
    prefetch_model(settings, reporter)
    return {"model_download": options.model}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode")
    parser.add_argument("preview", type=Path)
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        with ProgressReporter("json", update_interval=PROGRESS_UPDATE_SECONDS) as reporter:
            reporter.update("starting", "Starting the local job…")
            result = run(args.mode, args.preview, args.arguments, reporter)
        args.preview.with_name(RESULT_FILENAME).write_text(json.dumps(result), encoding="utf-8")
        return 0
    except KeyboardInterrupt:
        return 130
    except RequestInvalid:
        from transcriber.diagnostics.messages import ErrorMessage

        message = ErrorMessage(
            "SETTINGS_INVALID",
            "Some settings cannot be used together.",
            "Review the source, language, timing and export choices.",
            2,
        )
    except TranscriptionError as exc:
        message = exc.message
    except OSError:
        message = IO_FAILED
    except Exception:
        message = UNEXPECTED_FAILURE
    from transcriber.cli.presentation import show_error

    return show_error(message, "json")


if __name__ == "__main__":
    raise SystemExit(main())
