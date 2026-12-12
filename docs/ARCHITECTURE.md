# CLI architecture

`src/` is the installed package root. Feature folders contain their own policy constants and focused operations:

| Feature | Responsibility |
| --- | --- |
| `cli` | Parse arguments, orchestrate a job, present outcomes |
| `ingestion` | Validate locations, retrieve platform/direct media, enforce input limits |
| `audio` | Decode selected audio, preserve its playback timeline, collect signal statistics |
| `captions` | Select/retrieve original YouTube tracks and preserve cue timing/provenance |
| `transcription` | Load prepared PCM and invoke local speech recognition |
| `transcripts` | Domain records, timestamp validation and JSON data serialization |
| `exporting` | Generate traceable run filenames, group subtitle cues, render formats and publish outputs |
| `feedback` | Progress events, live terminal rendering, plain/JSON feedback |
| `diagnostics` | Stable safe error definitions |

Start tracing a job at `cli/app.py`, then `cli/pipeline.py`. Provider and network calls remain in adapters. Tests mirror feature names. Research documents describe broader future work; the CLI guide describes the implemented product.

The pipeline downloads or resolves a source, decodes once to canonical mono PCM, retains timestamp gaps, fingerprints the source, recognizes speech, validates timing, then writes exports. Word timing uses Whisper cross-attention/DTW and is labeled as such. Forced alignment and speaker labels remain future work.

YouTube first attempts usable provider captions unless `--audio-only` is set. Caption success skips media acquisition/acoustic inference; failure is recorded before the audio path runs. Cues have no fabricated word boundaries. Other sources use audio. Schema 1.3 adds `generation` provenance, caption-versus-speech intervals and separate caption payload hashes.

Prepared PCM is read in bounded blocks into a float32 waveform for the recognizer. Passing an array also avoids faster-whisper 1.2.1's media-reader use of the removed PyAV `metadata_errors` argument while retaining current PyAV. Decode remains streamed, but inference keeps the waveform and additional model/VAD buffers in memory. Four hours of 16 kHz float32 audio alone needs about 879 MiB; model/intermediate memory is additional. This is not a streaming inference service.

Container playback start is the time origin. Frames with later start times create silent padding. Small overlaps caused by resampling are trimmed; larger backward jumps fail explicitly. Statistics are measured on the prepared mono signal, not claimed as complete original-channel quality analysis. Speech detection is handled by Silero within faster-whisper.

Source media and prepared audio are temporary and removed on exit. Model weights persist in the configured model directory. Transcript outputs persist until the user deletes or explicitly overwrites them. Export publication is atomic per file and protects source paths, symlinks and existing files; the whole multi-format export is not a transactional bundle.

Outputs share a UTC/source/run stem, with full run identity and source identifiers in JSON. Schema 1.2 also records original provider segment bounds (`provider_start`/`provider_end`) while deriving a segment envelope that contains the original word times. Word boundaries are not clamped or reordered; global timing validation still applies. This avoids falsely rejecting a valid word ending slightly outside its provider's coarse segment. Optional labels supplement provenance rather than replace it. The naming contract and Git exclusions are documented in [OUTPUT_NAMING.md](OUTPUT_NAMING.md).

## Dependencies

`uv.lock` records exact current stable resolutions, hashes and supported Python metadata. Install with `uv sync --extra dev --locked`. `pyproject.toml` expresses direct dependencies and minimum supported versions. Run `uv lock --upgrade` deliberately, sync, audit and test before committing an upgrade. Do not select prereleases by default.

Native decoder changes require actual decode/inference smoke tests in addition to mocked unit tests. Model weights are separate downloads and are not covered by the Python lockfile. Current result metadata records the engine version, requested model, actual device/compute type, timing method and VAD settings; a cryptographically pinned model revision is future work.
