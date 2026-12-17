# Security boundary and implemented controls

This is a single-user local CLI. It is not ready to accept untrusted remote jobs as a public service. The OWASP sources and repository rules are in [AGENTS.md](../AGENTS.md).

Implemented controls:

- Input size limits apply to local files and streamed downloads; decoding enforces timeline/duration limits.
- Platform host matching is exact. The [social site registry](../src/transcriber/ingestion/social_sites.py) restricts public post paths and extractor names. [Share resolution](../src/transcriber/ingestion/social_links.py) checks each redirect against the same service and strips query tags before requesting another share URL. Share codes and IP addresses remain visible to the service. HTTP(S) URL credentials are rejected; exported URLs omit query/fragment tokens.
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

## API key protection

Local transcription needs no hosted speech API key. Optional [provider storage](../CLI_GUIDE.md#manage-provider-keys) accepts secret input only at a hidden interactive prompt. If echo suppression fails, input stops. Key management alone never sends audio. Gemini jobs can incur charges. Never paste a key into a URL, CLI argument, website field, transcript or assistant prompt.

The [vault](../src/transcriber/providers/vault.py) uses named OS entries scoped by provider and profile. The project writes no plaintext or encrypted credential files of its own. Storage protection depends on the operating system and user account.

- macOS uses [Keychain](https://developer.apple.com/documentation/security/secitemupdate(_:_:)) generic passwords with in-place updates.
- Windows uses [Credential Manager](https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentialw) generic credentials persisted for the current user on this computer.
- Linux requires an existing unlocked [Secret Service](https://specifications.freedesktop.org/secret-service/latest/) default collection. Confirm that your desktop service encrypts its store before saving real keys. The API cannot certify encryption at rest. Locked or ambiguous entries are refused. Unsupported systems have no file fallback.

The browser and agent can check key status and request transcription without receiving credentials. The worker reads the key from the OS store and checks for changes after approval. It sends the selected WAV and optional language setting to the fixed [Google Interactions endpoint](https://ai.google.dev/gemini-api/docs/interactions) over HTTPS with the key in a header. It disables interaction storage with `store: false`. [Google data policies](https://ai.google.dev/gemini-api/terms) still apply. There are no automatic retries or redirects.

The five-minute review page binds to loopback and checks the host, origin, random path, form token and consent. Keep its URL private. These controls cannot establish human identity or prevent software with local access from simulating a browser. Use a trusted host and assistant.

For status checks, the backend may briefly handle a credential in memory to check status on Windows. Profile names are visible to the OS and must not contain sensitive information. Any program running with sufficient access under the same user may be able to read credentials. These checks do not isolate an untrusted assistant with an unrestricted shell.

- The Python launchers filter known provider variables from setup and worker environments. The CLI, web and agent executables discard them at startup. The guided shell launchers also clear the standard uppercase names before setup. See [the list](../src/transcriber/credentials.py). Offline settings remain available.
- This reduces accidental forwarding. It cannot remove secrets from the parent shell, erase all copies in memory, protect an already compromised account or detect every possible credential name. Embedded library callers must manage their own process environment.
- [Security checks](QUALITY_CHECKS.md#provider-credential-checks) exercise synthetic values and scan Git history. Keep [GitHub push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection) enabled where available. A CI scan detects issues after the push. A clean result does not certify that no secrets exist.
- Any future provider integration must use a verified secure credential store, keep keys out of browser and agent state, and refuse plaintext fallback. A secret store accessible to the same user may also be accessible to other processes running as that user. See [OWASP secrets management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html).

If a credential may have leaked, revoke or rotate it with the provider promptly. Check access logs, usage and charges. Remove exposed copies from files and logs and follow [GitHub's remediation guidance](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/remediating-a-leaked-secret). Deleting a file or disconnecting a client does not revoke the key.
