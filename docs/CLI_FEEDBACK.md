# Error messages and progress: research and implementation

Reviewed 12 December 2026. This document describes the CLI's feedback contract. Sources inform the recommendations; error codes, output modes and thresholds are project choices.

## Errors

A useful message explains the failure and a concrete recovery action. GOV.UK's guidance favors specific, plain language and consistent wording; its page-placement advice applies to web forms rather than this CLI. [GOV.UK error messages](https://design-system.service.gov.uk/components/error-message/)

OWASP recommends handling failures centrally, avoiding sensitive implementation details in responses and testing error paths. For this CLI, expected failures get specific safe messages, while unknown failures use a general message. Raw exception text, signed URLs and stack traces are not printed. No remote diagnostic upload or persistent debug logging is implemented. [OWASP error handling](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet), [OWASP developer guidance](https://devguide.owasp.org/en/04-design/02-web-app-checklist/10-handle-errors-exceptions/)

The application renders failures consistently:

```text
Error [FILE_NOT_FOUND]: The media file could not be found.
Next: Check the file path and quote paths that contain spaces.
```

Definitions live in `src/transcriber/diagnostics/messages.py`; presentation lives in `src/transcriber/cli/presentation.py`. Media/network features raise typed application errors. The outer CLI boundary converts known OS/import failures and catches otherwise unexpected exceptions without exposing their raw text.

Messages distinguish missing files, unsupported sources, unsafe/private destinations, HTTP access failures, rate limits, limits exceeded, unavailable audio tracks, unreadable media, model-loading failures, inference failures, inconsistent timing and output conflicts. Platform extraction inspects nested typed exceptions first, then matches known upstream reports to fixed safe messages. DNS, timeout, TLS, sign-in/access, format and JavaScript problems get specific codes. Logger warnings retain only a classified hint; raw text is discarded. Message matching is a compatibility heuristic, not proof of a platform's internal state. Unknown failures retain `EXTRACTION_FAILED`. Do not infer a precise cause that the program cannot establish.

YouTube runtime checks follow yt-dlp's JavaScript integration requirements; supported engines and versions can change. Use the current upstream list rather than recommending a downloader upgrade for an unrelated network failure. [yt-dlp EJS documentation](https://github.com/yt-dlp/yt-dlp/wiki/EJS)

`--error-format json` supplies `type`, stable `code`, readable `message`, recovery `action` and `exit_code`. Codes are supplemental identifiers, not substitutes for an explanation. Argument parser failures still use argparse text. Success returns `0`; usage/input errors return `2`; operational failures return `1`; Ctrl+C returns `130`.

Do not blame the person for a network/server/model failure or say an error is recoverable by retrying when it is permanent. Avoid jokes, jargon and unnecessary apologies. For script consumers, emit diagnostics to stderr and reserve stdout for output paths. [Command Line Interface Guidelines](https://clig.dev/)

## Progress

Visibility of the current state reduces uncertainty during long work. NN/g distinguishes animated busy indicators from measurable completion and recommends immediate feedback. These principles transfer to CLI work; web timing recommendations do not establish transcription performance. [NN/g progress indicators](https://www.nngroup.com/articles/progress-indicators/)

This CLI immediately acknowledges a job and announces source inspection, download, decoding/analysis, source fingerprinting, model loading, speech detection/transcription and export. A terminal display uses Rich's context-managed progress components, including elapsed time, measurable percentages and estimated stage time remaining. Unknown totals use an indeterminate indicator. [Rich progress documentation](https://rich.readthedocs.io/en/stable/progress.html)

- `--progress auto` selects a live display for a terminal or plain logs when redirected.
- `--progress plain` emits readable stage lines and throttled updates with elapsed time.
- `--progress json` emits newline-delimited progress events on stderr, with stage, completed amount, total, unit and elapsed seconds.
- `--progress none` or `--quiet` suppresses routine updates; warnings and failures remain visible.

Download totals can be unknown or extractor estimates. Decoding/transcription progress uses original-media seconds, not words recognized. Advancing over silence is normal and does not assert that speech exists there. No made-up whole-job percentage combines unrelated stages, and no guaranteed completion time is promised. Only successful export produces the completion summary and paths.

Download feedback includes bytes received, reported or estimated total, and transfer rate in B/s, KiB/s or MiB/s. Estimated sizes are prefixed `~`. Final media and model download summaries appear as terminal messages and as `downloaded` and `model_downloaded` events in JSON. Model progress distinguishes bytes ready on disk from network bytes in `transferred_bytes`, since the Hub can reuse or compress chunks. Speed appears when the download reports network bytes. Cached model loads skip download feedback.

Plain/JSON output sends a heartbeat during long intervals without an update. This means the process is still running, not proof that inference is advancing. Interactive animation similarly indicates activity, not a health guarantee. Network timeouts and input limits are independent controls. Suppress unrelated provider progress so it does not corrupt machine-readable feedback.

## Tests and limits

Test safe messages without stack traces/tokens, stable codes/exit status, JSON parsing, quiet behavior, no ANSI escapes in redirected output and completion only after export. Test interactive rendering separately from non-interactive snapshots. Unsupported argument values are validated before downloading or loading weights.

The CLI does not yet expose diagnostic logs, resume interrupted inference or roll back an entire set of export files as a transaction. Each individual export is published atomically; an export-stage interruption may leave a subset of completed files. Never report that cancellation removed pre-existing outputs.
