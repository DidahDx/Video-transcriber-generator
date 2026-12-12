# User-reference audio regression tests

Both requested links, their test manifest, and the supplied transcripts are stored locally under the Git-ignored `tests/fixtures/references/`. Fresh checkouts run the synthetic tests. Restore the local fixtures before opting into either reference benchmark mode.

| Case | Content | Reference |
| --- | --- | --- |
| `hz1_UhKSKGQ` | Singing over music | 29 timestamped lines, including sound annotations |
| `ZvqYNSnsIDY` | Spoken studio tour | 286 timestamped lines, ending at 30:09 |

The original text is not model output. Reference wording may contain mistakes and timestamps are approximate. Sound labels such as `[music]`, `[singing]` and `[applause]` are preserved in the fixture but excluded from text scores. This version does not validate sound-event detection.

## Normal test suite

```bash
source .venv/bin/activate
pytest -q
```

Reference parsing/scoring tests run offline. Actual media tests are skipped unless explicitly enabled. The existing local HTTP test still needs loopback socket permission in a sandbox.

## Download and transcribe both links

```bash
pytest -s -q -m live_audio --run-live-audio --audio-test-vad both
```

This needs network access, Node.js/Deno and cached/downloadable model weights. It downloads each case once and compares speech filtering on/off using the same prepared audio. `-s` shows download size/speed and inference progress. Reports and actual generated TXT/JSON/SRT/VTT files go to Git-ignored `test-results/reference-audio/`.

Options:

```bash
# Evaluate only the production-default filtering profile
pytest -s -q -m live_audio --run-live-audio --audio-test-vad on

# Evaluate without speech filtering
pytest -s -q -m live_audio --run-live-audio --audio-test-vad off

# Compare another Whisper checkpoint; first use may download its weights
pytest -s -q -m live_audio --run-live-audio --audio-test-model large-v3

# Select one reference case
pytest -s -q -m live_audio --run-live-audio -k hz1_UhKSKGQ
```

These are actual inference runs, explicitly bypassing the CLI's new YouTube-caption preference. A caption result is not accepted as an ASR benchmark artifact. A blocked source fails retrieval rather than being scored as an empty successful transcript.

## Evaluate previously generated artifacts offline

```bash
pytest -q -m live_audio --reference-artifacts=test-results/reference-audio --audio-test-vad=both
```

This reads saved complete generated transcript JSON, validates timing/source identity and re-scores the references. It does not run new inference or require network. The report labels this mode explicitly; the model/configuration comes from the artifact, so `--audio-test-model` only applies to fresh inference. Keep all four related exports when evaluating export checks.

## What fails and why

Each case has separate export/retrieval checks and a recognition-quality gate. Passing retrieval is not evidence of acceptable lyrics.

- The gate checks selected phrases in windows from 6 seconds before to 12 seconds after each reference timestamp.
- An anchor matches when at least 70% of its expected tokens occur in order in that window, using word timestamps. This is coarse phrase/timing coverage, not millisecond alignment accuracy.
- The provisional coverage target is 60% of anchors for music and 80% for spoken speech. Targets are explicit project criteria, not established public benchmark standards.
- With `--audio-test-vad both`, both profiles get reports and the gate grades the measured case recommendation: **off for music**, **on for spoken speech**. Selecting `on` or `off` explicitly grades that setting for both cases. Product-side music detection/routing is not implemented.
- Whole-reference normalized word error rate is reported, not used as a strict gate, because user-reference wording/numbers/names can differ from accurate ASR formatting. WER may exceed 100% when insertions are numerous.

The filtering-on music baseline is a known failing quality case: `--audio-test-vad on` still fails that gate. Filtering off passes the same coverage threshold; reference WER remains around 30%, so coverage is not perfect lyrics. Neither thresholds nor expected words were loosened. Candidate failures are recorded without fabricated transcripts. See [engine research](FREE_TRANSCRIPTION_ENGINES.md) and [measured YouTube results](YOUTUBE_TRANSCRIPTS.md).
