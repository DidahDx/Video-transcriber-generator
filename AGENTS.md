# Project instructions

These instructions apply to the entire repository. The user requested feature-based organization, single-purpose functions, short files, named constants/configuration instead of hard-coded policy, current stable dependencies, and researched OWASP guidance. Continue the working CLI implementation and real-audio validation; do not stop at documentation.

## Product scope

### Core changes apply to both interfaces

- Implement every new or changed core capability through both the CLI and the web app in the same change. Core capabilities include media ingestion, audio preparation, speech recognition, alignment, timestamp generation, model and cache management, export formats, and export verification.
- Put shared processing rules, defaults, validation, and result metadata in the feature package that owns them. Have both entry points call the same behavior. Keep argument parsing, HTTP request handling, terminal output, and browser rendering in their respective interface layers.
- Give equivalent inputs and settings the same core outcome, including offline and cache behavior, recognition settings, timestamp semantics, output integrity, and domain error codes. Preserve interface-specific access controls and represent errors with appropriate exit codes or HTTP responses.
- Verify each changed core operation through the public CLI and web entry points. Cover a representative successful result and the relevant failure, cancellation, or offline case. Use feature-level tests for processing rules and entry-point tests for argument or request mapping.
- Update both [the CLI guide](CLI_GUIDE.md) and [the web guide](docs/WEB_GUIDE.md) with the corresponding commands or controls. Browser playback highlighting, drag-and-drop, and terminal formatting belong to their respective interfaces. If the user explicitly requests a core change in one interface only, document that scope and the counterpart still needed.

These rules apply the ports and adapters pattern and behavior-focused testing to this repository. [Alistair Cockburn’s original architecture article](https://alistair.cockburn.us/hexagonal-architecture), [AWS design guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/hexagonal-architecture.html), [Google guidance on testing behavior](https://testing.googleblog.com/2014/04/testing-on-toilet-test-behaviors-not.html)

### Local inference and user costs

- Use Codex for development. Default to offline-capable local recognition and alignment. Only explicit Gemini jobs may send selected audio after showing the estimated cost and obtaining fresh user approval for each upload. Never send supplied lyrics or allow an assistant to approve.
- Prioritize local code for media retrieval, timing, and export, then offline AI models for recognition and alignment. Keep local use free of provider fees and credentials. Never add automatic cloud fallbacks or retries. Test provider requests with synthetic credentials and mocked transport. A first-time download of freely available model weights is allowed. Once dependencies and weights are available, local-file transcription must work with network access disabled.
- Use local audio inference for YouTube by default. Retrieve existing platform captions only with `--youtube-captions`. Do not upload media for caption generation.
- Treat earlier hosted-engine research as historical comparison. Evaluate local runtimes and model licenses for new features. Keep this rule when adding a song recognizer or aligner.

For YouTube caption mode, prefer retrievable original-language captions (non-ASR before automatic within the chosen language). Report unavailable captions without switching to audio. The default mode and the compatible `--audio-only` alias both skip caption requests. Local files, direct media and Twitch use audio.

Always distinguish `audio-asr`, `text-aligned`, `youtube-captions` and `youtube-auto-captions` in filenames and JSON `generation` metadata, plus TXT headers and WebVTT NOTE blocks. Keep SRT valid: method goes in its filename and detailed metadata in companion JSON when requested; never insert an unspoken subtitle as a label. Caption cues are not word alignment, audio analysis or proof of human review. Preserve missing probabilities/word times as unknown. Keep caption payload and supplied text hashes separate from media hashes. Keep unknown supplied line times null and out of subtitle cues. Subtitle readability checks must preserve measured timings.

Follow [docs/YOUTUBE_TRANSCRIPTS.md](docs/YOUTUBE_TRANSCRIPTS.md) for measured failures and YouTube research. Speech filtering retained only 23/179 seconds of the song; `--audio-only --no-vad` recovered coverage, with remaining wording errors. Default audio settings are not a universal music configuration. In comparison tests, grade each case's documented recommended VAD profile, or the user's explicitly selected profile, without weakening thresholds. Keep the inadequate filtering-on music baseline visible in reports.

Google's [10 December 2026 announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1/) describes Gemini Transcribe 1 on YouTube. Do not infer the model revision behind a particular existing track; leave it unknown unless supplied. [YouTube Help](https://support.google.com/youtube/answer/6373554) describes caption limitations and expressive audio labels. The [official caption API](https://developers.google.com/youtube/data/guides/implementation/captions?hl=en) requires edit-authorized OAuth for downloads; public yt-dlp retrieval has a different availability boundary.

Implement actual audio transcription from local audio/video paths, local `file://` URLs, YouTube/Twitch links, and direct HTTP(S) media URLs. The first version is a CLI. Preserve timestamps on the original media timeline and export TXT, JSON, SRT and WebVTT. Do not add a UI unless requested.

Never substitute downloaded captions or a supplied reference transcript for audio inference while claiming to have transcribed audio. Report ingestion and recognition results separately. A blocked link fails the ingestion check.

## Code organization and design

- Use the installed `src/transcriber/` package layout. Keep processing code in its feature package, such as `ingestion`, `audio`, `transcription`, `alignment`, `transcripts`, or `exporting`. Keep interface code in `cli` and `web`.
- Put tests under matching feature folders in `tests/`. Keep developer documentation under `docs/`. A feature's `constants.py` owns its policy values; typed settings own user-overridable configuration.
- Keep CLI argument parsing and presentation separate from orchestration. The pipeline should read as source resolution → audio preparation → inference → validation → export.
- Give each function one responsibility. Separate validation, network access, media decoding, inference, rendering and filesystem publication. Prefer explicit data inputs/results and dependency injection at external boundaries.
- Aim for functions under 40 logical lines and modules under 180 lines. These are this project's review thresholds, not Python standards. Refactor when a function or file collects unrelated responsibilities. Do not fragment cohesive logic into meaningless one-line wrappers solely to hit a count.
- Use descriptive filenames and absolute package imports so an error/import points to the owning feature. Avoid catch-all `utils.py`, monolithic service files, wildcard imports and unnecessary inheritance.
- Use dataclasses/type annotations for settings and domain records. Keep third-party objects at adapter boundaries. Avoid speculative frameworks, generic repositories or plugins before a second real use case exists.
- Keep docstrings for non-obvious behavior, especially timeline mapping and security boundaries. Comments should explain why.

## Constants and configuration

- Do not embed changeable defaults, thresholds, limits, retry counts, timeouts, supported hosts/formats, model choices or output/cache paths in processing functions. Define named constants in the feature that owns them and expose meaningful settings through the CLI.
- Never hard-code credentials, user paths, a user's sample URL, invented transcript data or environment-specific executable paths in production code. Test fixture values belong in tests/fixtures or test constants.
- Keep constants in uppercase and use typed settings for runtime overrides. Do not create a global dumping ground for unrelated values. Protocol syntax and explanatory error text may remain beside the implementation; they are not application configuration.
- Do not leave fake implementations, placeholder outputs or TODOs in a path presented as working.

## Git privacy

Keep unfinished research notes in the Git-ignored `docs/research/` directory. Promote the relevant documentation into tracked guides when the corresponding functionality is implemented and verified. Keep tracked documentation usable from a fresh checkout.

Keep imported media, caption payloads, user references, generated transcripts and their completion manifests, and credentials local. Use the ignored `imports/` folder for arbitrary import formats and `tests/fixtures/references/` for private benchmarks. Verify ignore coverage before staging changes. Never stage local credentials or imported files, including through a forced add. Keep user-provided text out of source and public fixtures. Use synthetic fixtures for tests that must run from a fresh checkout.

## Security: applicable OWASP guidance

Treat URLs, media bytes, container metadata and model output as untrusted. This is a local CLI, not a hardened public upload service. Do not claim OWASP certification or full server-side SSRF protection without implementation and tests.

### Files and media

- Probe/decode media; extension and MIME checks alone do not establish safety. Reject missing audio, corrupt media, unsupported codecs and invalid track selections with actionable errors.
- Enforce configurable input-byte and decoded-duration limits. Stream downloads/decoding rather than buffering arbitrary inputs. Bound retries, network waits and inference resources; document limits that remain unenforced.
- Use generated temporary paths, context-managed cleanup and output names confined to the selected output directory. Treat metadata filenames as display data. Never execute media or archive contents.
- Do not overwrite source media or existing outputs without explicit flags. Publish completed exports atomically where supported, reject unsafe paths and avoid following output symlinks into arbitrary targets.
- Run native decoders with the least necessary privileges. Before exposing a server, add process/container isolation, filesystem/network restrictions and OS resource limits; local validation alone does not sandbox a native decoder.

### URLs and network access

- Accept only deliberately supported schemes. Match platform hosts exactly; substring/suffix checks must not authorize lookalike domains.
- Validate redirect destinations as well as initial URLs, limit redirects and retain TLS certificate verification. Reject embedded URL credentials. Never log or export query tokens, cookies, authorization headers or signed media URLs.
- For direct remote downloads, block private/loopback/link-local/special-purpose destinations by default. Any local-network opt-in must be explicit and documented for trusted CLI use.
- DNS preflight alone does not defeat rebinding. A server implementation must connect only to validated IP addresses while preserving TLS hostname verification and validate every redirect, retry and alternate address. Extractor-managed requests also require enforced egress controls before server deployment.
- Do not add access-control bypasses, automatically read browser cookies or expose credentials to a downloader.

### Commands, secrets and errors

- Prefer Python/library APIs over shell commands. If subprocesses are necessary, pass an argument list with `shell=False`, validate arguments and use `--` where supported. Never interpolate user input into a shell command.
- Do not enable arbitrary remote model code (`trust_remote_code`) for inference. Keep secrets outside source control. Future hosted integrations must resolve scoped credentials in trusted code using a verified secure store. Never persist plaintext keys, expose them to browser or assistant state, or forward them through arguments, job options or child environments. Use synthetic credentials for [security checks](docs/QUALITY_CHECKS.md#provider-credential-checks).
- Return useful error messages without full credential-bearing URLs or stack dumps. Treat transcript text as data and escape it for any future HTML interface.

### Dependencies

- Verify the latest stable versions from the official registry or upstream release metadata at implementation/update time. Do not rely on remembered versions. Avoid prereleases unless the user explicitly requests one.
- Use current stable dependencies supported by the engine and Python runtime. If compatibility forces an older version, identify the constraint and document it; do not silently pin an obsolete package.
- Commit a reproducible lockfile. Upgrade deliberately with a vulnerability scan and relevant tests, including decoding/inference when native runtime packages change. Do not update silently on every transcription run.
- Keep model identity/revision and inference configuration in result metadata where available. Models and media decoders are supply-chain inputs too.

### GitHub Actions

- Check the official latest release of each action when adding or updating a workflow. Select the latest compatible stable release, pin its full commit SHA, and put the release tag beside it in a comment. [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)
- The test workflow uses checkout v7.0.1 and setup-uv v10.4.2, verified against upstream releases on 12 December 2026. setup-uv uses its newest checksummed uv build. [actions/checkout releases](https://github.com/actions/checkout/releases/latest), [astral-sh/setup-uv releases](https://github.com/astral-sh/setup-uv/releases/latest), [uv GitHub Actions guide](https://docs.astral.sh/uv/guides/integration/github/)
- Keep local and CI commands synchronized with [the quality checks guide](docs/QUALITY_CHECKS.md). Run Ruff lint and formatting plus pytest with strict configuration, markers, and resource warnings. Run the loopback HTTP test without model downloads or private fixtures. After the tests pass, benchmark the checksummed public speech sample on pushes, pull requests, and manual runs. Keep live YouTube reference evaluations opt-in.

## Timestamp and transcript integrity

- Preserve gaps, container/audio offsets and original-file time. Never concatenate speech intervals and forget their offset map.
- Recognition accuracy, alignment precision and speaker attribution are different properties. Label the actual timing method and avoid claiming forced alignment when using Whisper's native word timings.
- Coarse provider segment bounds may differ from the provider's word bounds. Preserve `provider_start`/`provider_end` and derive a containing segment envelope without changing word timestamps; do not mistake this for an acoustic alignment pass. Continue rejecting non-finite, negative, out-of-duration or out-of-order word timings.
- Validate finite, nonnegative, ordered boundaries against duration. Missing/uncertain timing must remain visible; never invent exact timestamps to fill missing data.
- Silence and unavailable audio are not speech. Keep partial results labeled; do not export an interrupted transcription as complete.
- Word timestamps remain numeric seconds in JSON. Round only for display/subtitle serialization. Subtitle grouping must not drop recognized words.
- Follow [docs/OUTPUT_NAMING.md](docs/OUTPUT_NAMING.md): generated transcript filenames include a UTC run timestamp, source provider/ID and run token; formats share one stem. Optional labels must not remove provenance. Preserve full identity/hash/run metadata in JSON and keep generated outputs Git-ignored, including custom directories inside this repository.

## Verification and communication

- Follow [docs/CLI_FEEDBACK.md](docs/CLI_FEEDBACK.md) for errors/progress. Expected failures explain what happened and how to recover. Keep stable error codes, plain language and safe details; do not expose raw exceptions or credentials. Argument errors and operational errors have distinct exit status.
- Show immediate, truthful stage feedback. Use measurable progress only when the amount is known, support plain/JSON/quiet modes, keep diagnostics on stderr and output paths on stdout. Do not invent whole-job percentages or guaranteed ETAs. Preserve non-interactive script behavior and Ctrl+C cleanup.

- Record immutable model identities for inference. Preserve the structured speech outcome contract and publish the bundle manifest only after all requested outputs. Test failures between output publications when changing that path.
- Run formatter/linter and meaningful tests for URL validation, limits, media decode, timeline preservation, export correctness and no-clobber behavior. Unit mocks do not replace an actual inference smoke test.
- Test a real local audio file, a video file and the user-supplied online sample where accessible. Document blocked access honestly. Never present copied reference text as a generated result.
- Update README commands, architecture/security notes and known limitations to match implemented behavior. Mark future functionality explicitly.
- Provide concise progress updates and state what changed, how it was verified, and remaining material limitations.

## Static and runtime quality checks

- Use the locked Ruff version for Python lint and formatting. Review [the quality checks guide](docs/QUALITY_CHECKS.md) before adding overlapping tools. Use actionlint to validate workflow changes.
- Use Python development mode in CI. Treat resource and unraisable-exception warnings as errors. Investigate unexpected retained resources with repeated runs, and compare profiler output with an import-only control before attributing native allocations to the CLI.

## Performance and thread ownership

- Use [the performance audit](docs/PERFORMANCE.md) when changing audio preparation, runtime threading, progress, or exports. Compare first-segment latency, wall time, peak RSS, cancellation, transcript accuracy, and timing with cached weights and identical inputs.
- Keep one calling-thread orchestrator and one native inference worker for a single CLI job. Budget native threads and memory across workers before introducing concurrency. Initialize native logging before starting concurrent stderr writers when changing startup.
- Preserve the original sample timeline, atomic export staging, and speech/song quality checks when bounding recognition memory. The maximum input duration is not an RSS guarantee.

## CLI building rules backed by research

Apply these rules when extending the CLI, and keep [CLI_GUIDE.md](CLI_GUIDE.md) synchronized with actual flags/defaults:

- Keep `--help` and `--version` fast and free of network/model operations. Use conventional positional input, named options and `--` for paths beginning with a dash. Keep argument parsing in its own module.
- Reserve stdout for result paths/data. Send progress, warnings and errors to stderr. Preserve meaningful exit codes and safe JSON errors/events for scripts; do not rely on color to convey meaning.
- Select live progress only for terminals. Redirected output must remain readable without control codes. `--quiet` suppresses routine status, not failures or important warnings.
- Downloads show bytes received, total when known, transfer speed when measured and estimated remaining time only when meaningful. Mark estimated totals; unknown totals must not get invented sizes or percentages. Finish with the actual downloaded amount even when a transfer is too fast for periodic updates.
- Use clear binary units (KiB/MiB/GiB and KiB/s/MiB/s), and numerical bytes/bytes-per-second in JSON. Keep transfer, decoding and transcription stages separate. Do not label stale or unavailable byte telemetry as a measured model-download speed.
- Make errors say what failed and provide an appropriate next action. Distinguish dependency, DNS/network, access, media, inference and output failures; never recommend a package upgrade as the cure for denied network permission.
- Support Ctrl+C with cleanup and exit 130; do not silently retry indefinitely or claim partial processing is complete. Do not overwrite existing/source files without explicit authorization.

Sources: [Command Line Interface Guidelines](https://clig.dev/) for standard streams, scriptability, help/errors and interactivity; [Rich progress documentation](https://rich.readthedocs.io/en/stable/progress.html) for measurable/indeterminate progress and download columns; [GOV.UK error guidance](https://design-system.service.gov.uk/components/error-message/) for concise failure/recovery wording; [OWASP error handling](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet) for safe diagnostic boundaries. The exact output layout is a project choice inspired by package-manager feedback, not a claim that another CLI prescribes this implementation.

## Audio engine selection and reference cases

- Evaluate African coverage first, starting with East African speech and expanding to other African countries before the largest populations outside Africa. Score language varieties, switches, names and timing independently. Route models based on tested speech characteristics or explicit language settings, without inferring a speaker’s nationality.

- Follow [docs/FREE_TRANSCRIPTION_ENGINES.md](docs/FREE_TRANSCRIPTION_ENGINES.md) when considering libraries/models. Separate runtime efficiency, recognition accuracy, alignment and diarization; they are different capabilities.
- Keep faster-whisper as the measured speech baseline. Qwen3-ASR is a singing-capable candidate; WhisperX/Qwen alignment, whisper.cpp on Apple hardware, Parakeet for supported-language throughput and sherpa-onnx for streaming are candidates for specific needs. These are researched recommendations, not proof of superiority or implemented adapters.
- Add another engine only after representative comparisons justify it. Prefer optional feature adapters and explicit user-selected use cases before automatic routing. Do not run all engines on every file by default.
- Keep specific YouTube test video IDs, links, titles, and reference excerpts in test files and fixtures only. Store local reference fixtures under `tests/fixtures/references/` and keep reference text separate from generated inference.
- Actual network/inference tests are opt-in. Retrieval/export checks and reference-quality gates are distinct. An inadequate lyric result must fail its quality gate; do not lower thresholds, fabricate text, mark a known failure as passed or silently replace audio recognition with captions.
- Treat provided timestamps as approximate anchors, not word-boundary truth. Their `[music]`, `[singing]` and `[applause]` labels are not proof our ASR detects sound events. Preserve raw references and document what scores exclude.

Primary engine sources: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Qwen3-ASR](https://huggingface.co/Qwen/Qwen3-ASR-1.7B), [Qwen aligner](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B), [WhisperX](https://github.com/m-bain/whisperX), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Parakeet model card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). Review current stable releases and code/model licenses before installation, keeping the base dependency lock reproducible.

## Research sources

Reviewed 12 December 2026. Feature grouping, single-responsibility rules and the size targets above are project decisions based on the user's requirements; the sources below support packaging, conventions and security controls rather than prescribing this exact architecture.

- [Python Packaging User Guide: src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/): separates installed application imports from repository files.
- [Python modules and packages](https://docs.python.org/3/tutorial/modules.html): packages organize module namespaces.
- [PEP 8](https://peps.python.org/pep-0008/): naming, imports and uppercase module constants.
- [OWASP File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html): layered file validation, safe storage/naming and size controls. Apply relevant controls to CLI media inputs; hosted upload/authentication concerns remain future work.
- [OWASP SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html): destination validation, redirect handling and network enforcement. DNS checks alone are insufficient.
- [OWASP OS Command Injection Defense](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html): prefer library APIs; separate command arguments from data.
- [OWASP Vulnerable Dependency Management](https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html): identify, assess and remediate vulnerable dependencies.
- [OWASP Error Handling](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet) and [GOV.UK error messages](https://design-system.service.gov.uk/components/error-message/): safe centralized failures and clear recovery instructions.
- [Command Line Interface Guidelines](https://clig.dev/), [Rich progress](https://rich.readthedocs.io/en/stable/progress.html) and [NN/g progress indicators](https://www.nngroup.com/articles/progress-indicators/): CLI stream conventions and truthful progress feedback. See the feedback document for how these were applied.
