# Quality checks

## Routine checks

Run these from the project folder after installing [uv](https://docs.astral.sh/uv/getting-started/installation/). They use the same Python version and lockfile as CI.

```bash
uv sync --locked --python 3.12 --extra dev
uv run --locked --no-sync ruff check start.py conftest.py src tests
uv run --locked --no-sync ruff format --check start.py conftest.py src tests
HF_HUB_OFFLINE=1 uv run --locked --no-sync python -X dev -m pytest -q -ra \
  --strict-config --strict-markers -W error::ResourceWarning \
  -W error::pytest.PytestUnraisableExceptionWarning
```

To apply formatting locally, run `uv run --locked --no-sync ruff format start.py conftest.py src tests`.

The [Tests workflow](../.github/workflows/tests.yml) runs these checks on pushes and pull requests. The suite exercises the local HTTP server, audio decoding and CLI cleanup without downloading weights. Private reference tests remain opt-in.

For browser startup measurements and reproduction commands, see the [web Lighthouse review](WEB_LIGHTHOUSE.md).

## Provider credential checks

Run the synthetic tests with the existing development environment. No real key is required. These cover process isolation, hidden input, status-only access, storage failures and simulated Windows and Linux API behavior. Run `tests/web/test_provider_status.py` with the browser tests to exercise the local status panel. For a native check use a unique disposable profile and random test values with [connect, status, replace and remove](../CLI_GUIDE.md#manage-provider-keys), then confirm absence. Never run a destructive check on an existing profile.

```sh
uv run --locked --no-sync python -m pytest -q tests/security
```

For local Git scanning use the official [Gitleaks release](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) for your platform. Verify the download against its release checksum. Run the first command before committing and the second to audit all locally available history, including merge changes.

```sh
gitleaks git --pre-commit --staged --redact=100 --ignore-gitleaks-allow .
gitleaks git --redact=100 --ignore-gitleaks-allow --log-opts="--all --diff-merges=first-parent" .
```

The [Tests workflow](../.github/workflows/tests.yml) runs the history scan in a separate read-only job on pushes, pull requests and manual runs. It verifies the Linux scanner archive against a pinned SHA-256. Check **Actions → Tests → Scan Git history for secrets**. Findings or a scanner failure fail that job. No scan report is uploaded. Run the staged check separately for uncommitted changes. Neither Git scan covers untracked or ignored files. See [API key protection](SECURITY.md#api-key-protection) for limitations and incident response.

## Score speech and timing

The CI speech smoke pins the Whisper revision, checks a known phrase and verifies the JSON file against its completion manifest. Run the same check with a cached model and the checksummed public sample from the workflow.

```bash
HF_HUB_OFFLINE=1 uv run --locked transcribe imports/sample.wav --language en --model small \
  --model-revision 536b0662742c02347bc0e980a01041f333bce120 --formats json
uv run --locked python -m tests.reference_audio.scorecard tests/reference_audio/public_speech.json \
  "transcripts/<run>.json" --verify-smoke
```

For an authorized local reference, omit `--verify-smoke` and provide a JSON reference with `slice`, `source_sha256` and `text`. Add `word_anchors` as entries containing the zero-based `word_index` in the normalized reference text, plus human-checked `start` and `end` seconds. Save these local references under `imports/`. The report includes WER, CER, matched-anchor coverage, median and p95 boundary error, and false words per minute for empty references. The public CI clip has an independent text reference and no manual word boundaries.

## Which checker to use

| What you want to catch | Tool and when to use it |
| --- | --- |
| Python style, import order and common mistakes | **Ruff** is the closest match to ktlint here. This repo uses locked Ruff 0.17.7, confirmed as the latest stable release on 12 December 2026. Its existing rule set covers imports, common Python bugs and obsolete syntax. The same tool formats code, so separate Black, isort and Flake8 installations would duplicate these checks. [Ruff lint](https://docs.astral.sh/ruff/linter/) · [Ruff format](https://docs.astral.sh/ruff/formatter/) · [Ruff 0.17.7](https://github.com/astral-sh/ruff/releases/tag/0.17.7) |
| Runtime policy violations | Use **Python development mode and strict pytest**. Development mode checks allocator and resource usage and enables crash tracebacks. CI treats `ResourceWarning` and pytest reporting of unraisable exceptions as errors. Pytest also rejects unknown configuration and markers. Unclosed resources can trigger these diagnostics, while retained arrays and native allocations need separate measurement. [Python development mode](https://docs.python.org/3.12/library/devmode.html) · [Pytest warning capture](https://docs.pytest.org/en/stable/how-to/capture-warnings.html) |
| Workflow mistakes | Use **actionlint** for Action inputs, expression types and workflow syntax. To check locally with Go installed, run `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.12 .github/workflows/tests.yml`. The current workflow was checked with that release. [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) |
| Incorrect types | Consider **mypy** when typing feature boundaries. Start with typed settings, request records and transcript models. Add checks for native-library adapters after verifying their stubs. [Gradual mypy adoption](https://mypy.readthedocs.io/en/stable/existing_code.html) |
| Known dependency vulnerabilities | **pip-audit** is already available in the dev environment. Use it during dependency updates and provide registry access during the audit. [PyPA pip-audit](https://github.com/pypa/pip-audit) |

Android StrictMode checks for work such as disk and network I/O on the UI thread, along with resource misuse. This CLI is synchronous and has no UI thread. Disk reads on its calling thread are expected. Python development mode is the useful analogue for resource misuse. If an asyncio interface is introduced, asyncio debug mode can report slow callbacks and unsafe calls from other threads. Future hard CPU, memory or cancellation limits belong at the worker-process or OS boundary. [Android StrictMode](https://developer.android.com/reference/android/os/StrictMode) · [asyncio debug mode](https://docs.python.org/3.12/library/asyncio-dev.html#debug-mode) · [Unix resource limits](https://docs.python.org/3.12/library/resource.html)

## Measure transcription performance

### On GitHub

The benchmark runs automatically after tests pass on pushes and pull requests. To run it manually, open **Actions → Tests → Run workflow**. GitHub requires the workflow to be present on the default branch for manual dispatch. The benchmark downloads the checksummed public recording, prepares the model cache, then runs a fresh offline transcription. Read elapsed wall time, CPU time and peak RSS in the job summary. Stage timings appear in the step log. Shared-runner results are measurements for comparison without a fixed pass/fail speed threshold. [GitHub manual dispatch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)

### Locally

Follow the [public sample instructions](../CLI_GUIDE.md#try-the-public-sample) once to download the recording and cache the model. On macOS, run:

```bash
HF_HUB_OFFLINE=1 /usr/bin/time -l .venv/bin/transcribe imports/sample.wav \
  --language en --model small --device cpu --compute-type int8 \
  --cpu-threads 4 --formats json --progress plain
```

Use `/usr/bin/time -v` on Linux. macOS reports maximum RSS in bytes and GNU time reports it in KiB. Repeat the measurement with the same source and settings before comparing. Use [the performance report](PERFORMANCE.md) for the baseline and memory findings.

| Question | Performance checker |
| --- | --- |
| Which Python functions take time? | **cProfile** is built in. Run `HF_HUB_OFFLINE=1 .venv/bin/python -m cProfile -s cumulative -m transcriber imports/sample.wav --language en`. Use its report to locate hot functions, then time an unprofiled run for latency. [Python profilers](https://docs.python.org/3.12/library/profile.html) |
| Is a small operation faster after a change? | **pyperf** runs warmups and measurements in separate processes. Use it for PCM conversion or subtitle rendering. Use end-to-end timing for model load, inference and exports. [pyperf](https://pyperf.readthedocs.io/en/stable/runner.html) |
| Where is a running process spending CPU time? | **py-spy** samples Python stacks and can inspect threads. Native stack support and attachment permissions depend on the OS. [py-spy](https://github.com/benfred/py-spy) |
| What keeps memory alive between jobs? | Use **tracemalloc** snapshots for Python allocations and compare them with RSS. Use **Memray** for native allocation stacks on Linux or macOS, or Apple's `leaks` on macOS. For an exit-time scan, compare against an import-only process and inspect whether allocation counts grow with jobs. [tracemalloc](https://docs.python.org/3.12/library/tracemalloc.html) · [Memray](https://bloomberg.github.io/memray/overview.html) |
