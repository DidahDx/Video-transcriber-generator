import json
import sys

from transcriber.diagnostics.messages import ErrorMessage
from transcriber.feedback.reporter import ProgressReporter


def show_error(message: ErrorMessage, format_name: str = "text") -> int:
    if format_name == "json":
        print(
            json.dumps(
                {
                    "type": "error",
                    "code": message.code,
                    "message": message.summary,
                    "action": message.action,
                    "exit_code": message.exit_code,
                }
            ),
            file=sys.stderr,
        )
    else:
        print(f"Error [{message.code}]: {message.summary}\nNext: {message.action}", file=sys.stderr)
    return message.exit_code


def show_result(result, reporter: ProgressReporter):
    warnings = list(result.transcript.warnings)
    quality = result.transcript.subtitle_quality
    if quality and (count := quality["flagged_cue_count"]):
        warnings.append(
            f"{count} subtitle cue(s) may be difficult to read. See subtitle_quality in JSON."
        )
    for warning in warnings:
        if reporter.mode == "json":
            print(json.dumps({"type": "warning", "message": warning}), file=sys.stderr)
        else:
            print(f"Warning: {warning}", file=sys.stderr)
    reporter.update(
        "completed",
        f"Completed: {len(result.transcript.segments)} segments; "
        f"language={result.transcript.language}; method={result.transcript.generation['method']}; "
        f"{len(result.paths)} output files.",
    )
    for path in result.paths:
        print(path.resolve())
