# CLI architecture

`src/` is the installed package root. Feature folders contain their own policy constants and focused operations:

| Feature | Responsibility |
| --- | --- |
| `cli` | Parse arguments, orchestrate a job, present outcomes |
| `ingestion` | Validate locations, retrieve platform/direct media, enforce input limits |
| `audio` | Decode selected audio, preserve its playback timeline, collect signal statistics |
| `captions` | Select/retrieve original YouTube tracks and preserve cue timing/provenance |
| `transcription` | Load prepared PCM and invoke local speech recognition |
| `alignment` | Compute English CTC word timing locally with a pinned ONNX checkpoint and bounded audio windows |
| `transcripts` | Domain records, timestamp validation and JSON data serialization |
| `exporting` | Generate traceable run filenames, group subtitle cues, render formats and publish outputs |
| `feedback` | Progress events, live terminal rendering, plain/JSON feedback |
| `diagnostics` | Stable safe error definitions |

Start tracing a job at `cli/app.py`, then `cli/pipeline.py`. Provider and network calls remain in adapters. Tests mirror feature names. Research documents describe broader future work; the CLI guide describes the implemented product.

The pipeline downloads or resolves a source, decodes once to canonical mono PCM, retains timestamp gaps, fingerprints the source, recognizes speech, validates timing, then writes exports. Word timing uses Whisper cross-attention/DTW and is labeled as such. Optional forced alignment refines English word timings or aligns supplied text. The latter has separate provenance and skips Whisper. Speaker labels remain future work.

YouTube uses the audio pipeline by default. The explicit `--youtube-captions` route retrieves an existing track without downloading or transcribing the audio. If captions are unavailable, it reports an error. Cues have no fabricated word boundaries. Other sources use audio. Schema 1.3 adds `generation` provenance, caption-versus-speech intervals and separate caption payload hashes. Schema 1.4 adds alignment provenance and subtitle readability reports. Schema 1.5 adds the structured speech outcome, exact model provenance and the manifest filename.

Prepared PCM stays in a temporary WAV. Recognition reads one float32 window at a time and reuses the model between windows. Array input also avoids faster-whisper 1.2.1's obsolete PyAV media-reading path. The planner looks for a quiet cut before the 120-second default limit and adds up to two seconds of context on each side. Words are assigned by their timestamp midpoint. The stitcher removes an immediate same-word overlap at a seam and preserves original-time offsets. Results remain in memory until publication, and the prepared WAV uses disk in proportion to the full source duration.

Container playback start is the time origin. Frames with later start times create silent padding. Small overlaps caused by resampling are trimmed; larger backward jumps fail explicitly for ordinary inputs. For Twitch VODs downloaded as HLS MPEG-TS, clock resets may be reconstructed when the decoded timeline matches the provider's advertised duration. JSON records the number of corrected jumps and the timing method. Statistics are measured on the prepared mono signal, not claimed as complete original-channel quality analysis. Speech detection is handled by Silero within faster-whisper.

Source media and prepared audio are temporary and removed on exit. Model weights persist in the configured model directory. Transcript outputs persist until the user deletes or explicitly overwrites them. Export publication is atomic per file and protects source paths, symlinks and existing files. A same-stem lock serializes publication. The writer stages the requested formats and their checksums, invalidates any previous same-stem manifest before replacement, then publishes the completion manifest last. An interrupted publication can leave a subset of exports without a manifest.

Outputs share a UTC/source/run stem, with full run identity and source identifiers in JSON. Schema 1.2 also records original provider segment bounds (`provider_start`/`provider_end`) while deriving a segment envelope that contains the original word times. Word boundaries are not clamped or reordered; global timing validation still applies. This avoids falsely rejecting a valid word ending slightly outside its provider's coarse segment. Optional labels supplement provenance rather than replace it. The naming contract and Git exclusions are documented in [OUTPUT_NAMING.md](OUTPUT_NAMING.md).

## Dependencies

`uv.lock` records exact current stable resolutions, hashes and supported Python metadata. Install with `uv sync --extra dev --locked`. `pyproject.toml` expresses direct dependencies and minimum supported versions. Run `uv lock --upgrade` deliberately, sync, audit and test before committing an upgrade. Do not select prereleases by default.

Native decoder changes require actual decode/inference smoke tests in addition to mocked unit tests. Model weights are tracked separately from the Python lockfile. Whisper metadata records the resolved Hub snapshot commit or a content fingerprint for local model files. It also records the effective tokenizer hash and, when used, the bundled Silero asset hash. The alignment module pins its ONNX revision and reports whether the model was loaded. [Hugging Face snapshot download](https://huggingface.co/docs/huggingface_hub/package_reference/file_download)
