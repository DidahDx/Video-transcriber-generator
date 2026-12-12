# Security boundary and implemented controls

This is a single-user local CLI. It is not ready to accept untrusted remote jobs as a public service. The OWASP sources and repository rules are in [AGENTS.md](../AGENTS.md).

Implemented controls:

- Input size limits apply to local files and streamed downloads; decoding enforces timeline/duration limits.
- Platform host matching is exact. HTTP(S) URL credentials are rejected; exported URLs omit query/fragment tokens.
- Direct HTTP downloads resolve destinations, reject non-public/special addresses by default and connect to a selected validated IP. HTTPS preserves hostname verification/SNI and certificate validation. Each redirect is checked and pinned again. Direct downloads do not silently use environment proxies or `.netrc` credentials.
- `--allow-private-network` is an explicit opt-in for a trusted local media server. It does not affect platform extractor requests.
- Direct downloads have connect/read timeouts, a between-block deadline and limited redirects. A blocking read can last until its read timeout; DNS resolution has the operating system's resolver behavior.
- Downloaded names are generated in a private temporary directory. Media decoding restricts native protocols and demuxer formats to the implemented file formats; network playlists are not accepted as decoder input.
- No user-controlled shell command is constructed. The CLI does not automatically access browser cookies or run remote model code.
- Output names are sanitized and source-path/symlink conflicts rejected. Existing exports require `--overwrite`; temporary export files are cleaned.
- Expected failures use a safe centralized catalog. Raw upstream exceptions, signed URLs and stack traces do not appear in normal CLI errors.
- Native import-time diagnostics are captured temporarily before provider logging controls are available. Telemetry is disabled for ONNX Runtime, and provider progress is suppressed so JSON feedback stays parseable. This does not sandbox inference or supply a persistent diagnostic log.
- Dependencies are locked; tests cover key limit, validation, error and output-protection paths.
- Caption payloads have a separate 10 MiB limit and bounded format attempts, using validated-IP downloads. JSON3/WebVTT parsing executes no scripts or XML entities. Auto-translated tracks are excluded. Retrieval is not proof of acoustic analysis or human review, and its hash is not presented as a media hash.

Remaining boundaries:

- yt-dlp handles platform requests and CDN redirects internally. The direct-download IP policy does not wrap those requests. A future server needs enforced network egress controls for the extractor and decoder.
- Native decoders and inference run in the CLI process. Byte/duration validation is not an OS sandbox. Public deployment needs isolated workers, CPU/RAM/disk/process limits, job deadlines and tenant-specific storage/access controls.
- Inference uses bounded audio windows. Model, transcript, export and temporary WAV sizes still need resource budgets. Cancellation handles Ctrl+C; hard termination cannot guarantee temporary-directory cleanup.
- Model weights have independent provenance. Use `--model-revision` to pin the Hub commit and compare recorded hashes when using local model directories. Bundle checksums can verify export integrity against a trusted manifest. The manifest is unsigned.
- No malware scanner, authentication, hosted upload endpoint, rate limiter, encryption-at-rest layer or persistent diagnostic log is implemented. Their absence is not hidden behind an OWASP compliance claim.

For a dependency check, export runtime requirements from `uv.lock` and scan with `pip-audit`; an audit only covers known findings returned by the advisory service, not proof that the application is secure.
