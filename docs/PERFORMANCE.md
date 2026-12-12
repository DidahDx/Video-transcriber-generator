# Transcription performance and threading

Measured on 12 December 2026 on a MacBookPro18,3 (ARM64, 8 CPU cores, 16 GiB RAM) with CPython 3.12, faster-whisper 1.2.1, CTranslate2 4.9.2, and NumPy 2.5.5. These are single-run observations on one machine. Use repeated runs with representative audio before changing defaults.

## Local benchmark

Each run started a new CLI process. Model weights were already cached. The audio benchmark used Whisper small, CPU int8, beam size 5, default Silero VAD, word timestamps, English, and JSON export. The 66-second input repeats the 11-second public speech sample six times. The offline tests used `HF_HUB_OFFLINE=1`. Peak resident set size covers the whole CLI process, including native libraries. The first reported segment time is relative to the initial CLI progress event. [Sample source](https://github.com/ggml-org/whisper.cpp/tree/master/samples) · [Python resource usage](https://docs.python.org/3.12/library/resource.html#resource-usage)

| Input | CPU inference threads | Wall time | First reported segment | Peak RSS |
| --- | ---: | ---: | ---: | ---: |
| `--help` | | 0.05 s | | 19 MiB |
| 11 s, speech | 4 | 2.09 s | 2.0 s | 977 MiB |
| 66 s, repeated speech | 1 | 42.05 s | 19.7 s | 1.49 GiB |
| 66 s, repeated speech | 2 | 31.95 s | 15.7 s | 1.51 GiB |
| 66 s, repeated speech | 4 | 25.06 s | 11.4 s | 1.51 GiB |

- On 66 seconds of input, the run reached model loading within 0.4–0.6 seconds of initial feedback. With four threads, 66 seconds of audio took 25.06 seconds wall time (real-time factor 0.38). The 11-second sample took 2.54 seconds on the post-change repeat, illustrating run-to-run variation.
- The 1- and 2-thread runs returned identical word records. The 4-thread run had the same word count but different wording and segment boundaries on the repeated clip. A thread-count sweep needs both speed and accuracy checks, including native word timing and reproducibility. This sample does not establish which output is more accurate.
- With four inference threads, one OS sample during recognition listed 21 threads in the process. The CLI reported cancellation in 1.28 seconds after SIGINT in that run, exited with status 130 and removed temporary media before producing exports. Native operations can delay execution of Python's signal handler. [Python signals and threads](https://docs.python.org/3.12/library/signal.html#signals-and-threads)
- In separate processes the installed feature extractor alone peaked at 69 MiB (11 s), 136 MiB (66 s), and 440 MiB (300 s) for synthetic float32 input with no VAD. These are process peaks that include library imports. They characterize feature extraction and do not predict peak RSS for a full transcription.

Use the public recording in [the CLI guide](../CLI_GUIDE.md#try-the-public-sample). After downloading the default model and setting up the environment, repeat this on macOS from the project directory. Change the input and `--cpu-threads` for the sweep. Use GNU `time -v` on Linux and account for the platform-specific RSS units.

```bash
HF_HUB_OFFLINE=1 /usr/bin/time -l .venv/bin/transcribe \
  imports/sample.wav --language en --cpu-threads 4 --progress json --formats json
```

When comparing revisions, generate the repeated clip by concatenating six copies of the sample's PCM frames at the original format. Report the median and range over multiple fresh processes. Track startup and first segment separately from wall time, CPU time, peak RSS, temporary disk, cancellation latency, transcript word error rate (WER), and timestamp drift. Keep the model, input, VAD, beam size, and export formats fixed per comparison. Also benchmark real dialogue, noisy speech, singing, and long VODs with delayed starts, silence, and track offsets.

## Multi-hour sparse-speech benchmark

Run with the checksummed public clip and cached Whisper small weights.

```bash
uv run --locked python -m tests.reference_audio.long_recording imports/sample.wav --hours 1
uv run --locked python -m tests.reference_audio.long_recording imports/sample.wav --hours 4
```

The benchmark inserts the same 11-second speech clip three times, including across a nominal window boundary, and validates output visibility, manifest checksums, playback offsets and work-directory cleanup. It reports whole-job time, child peak RSS and a sampled temporary WAV disk peak. On the development Apple Silicon Mac, the one- and four-hour runs took 10.09 and 15.51 seconds, used about 964 and 1,062 MiB peak RSS, and wrote about 110 and 439 MiB of prepared audio. Both runs found all three utterances and had two word errors in the final excerpt. An independent one-hour run returned exit code 130 about 0.12 seconds after SIGINT during transcription, and cleanup left no temporary media or completion manifest. These are sparse-speech measurements. Sustained conversation, GPU behavior and restart checkpoints need separate work.

## Baseline execution model and limitations

| Stage | Execution | What to watch |
| --- | --- | --- |
| Input, hashing, PyAV decode, timeline reconstruction | The calling Python thread sequences the stages. PyAV runs native decode/resampling. | Decode only the selected audio track. Keep the PTS mapping and resampler flush. Direct HTTP writes bounded blocks to disk, then fingerprinting rereads the file before decode. [PyAV decoding and threading](https://pyav.basswood.io/docs/develop/cookbook/basics.html) |
| Recognition and validation | The calling thread consumes faster-whisper segments. CTranslate2 runs native inference with `cpu_threads` per worker and the upstream default of one worker. The bundled Silero session sets intra-op and inter-op thread counts to one. | `--cpu-threads` is an inference setting. Native libraries and progress can create auxiliary threads. Per-job executors multiplied by native threads can oversubscribe CPU cores and increase memory. [CTranslate2 performance](https://opennmt.net/CTranslate2/performance.html) · [faster-whisper model configuration](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/transcribe.py) · [Silero session configuration](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/vad.py) |
| Output | The calling thread validates and stages output files before publication. | JSON currently builds a nested dict and a complete rendered string. SRT and VTT independently compute cues. Preserve output validation and no-clobber behavior if profiling shows export is significant. |
| Progress | Rich owns terminal refresh. Plain and JSON modes use a Python heartbeat thread. Progress updates hold a lock while emitting. | Native bootstrap temporarily redirects process-wide stderr while progress threads are active. A slow initialization can capture a refresh or heartbeat. Initialize native libraries before concurrent writers and preserve an immediate startup message. [Python descriptor operations](https://docs.python.org/3.12/library/os.html#os.dup2) |

The prepared WAV uses 32,000 bytes per second. Before windowing, recognition allocated a full float32 waveform at 64,000 bytes per second. At the four-hour duration limit those are about 439 MiB of temporary WAV and 879 MiB of waveform alone. VAD can assemble another waveform, and faster-whisper extracts log-Mel features for the retained audio before yielding segments. Its windowed frames, spectral arrays, model and decoder state add to peak memory. The duration limit is a time bound. It does not bound RSS. Memory mapping the WAV alone leaves the engine's whole-input intermediates. [faster-whisper recognition path](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/transcribe.py) · [Feature extraction](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/feature_extractor.py)

PCM conversion now writes normalized samples directly into the float32 destination. This avoids a float64 result array of about 7.3 MiB for a full 60-second block. The conversion matched all signed 16-bit sample values exactly. The median isolated conversion time went from 0.624 ms to 0.402 ms per block over five sets of 100 iterations. The public sample's segments, words, timings and audio metadata matched before and after. These measurements isolate conversion and do not establish a whole-job speedup. [NumPy divide output and dtype](https://numpy.org/doc/stable/reference/generated/numpy.divide.html)

## Implementation priorities

1. **Validate long-recording quality and add restart checkpoints.** Bounded windows and playback-time clip ranges are implemented. Measure boundary accuracy on more representative recordings before choosing defaults for specialized workflows. Implement restart checkpoints after defining source, configuration and run compatibility.
2. **Keep one owner for CLI feedback.** Start native logging configuration before launching progress refresh workers. Check for cancellation between bounded units of work. Decouple decode-frame updates from terminal refresh, skip progress work early in quiet mode, and label inference progress as original audio position. A position is not the fraction of compute remaining when VAD removes silence. Keep stdout for result paths and preserve JSON stderr events when redirected.
3. **Tune inference on the target machine.** The measured four-thread default made sense for this one CPU workload. Keep one native worker for a single input. For future batch mode, bound the queue and budget `concurrent jobs × workers per job × inference threads` alongside decoder and runtime overhead. Benchmark faster-whisper batching only when hardware, memory, and quality allow it. Keep VAD configurations distinct for speech and songs. On Apple Silicon, compare an optional whisper.cpp backend with Metal or Core ML only after matching its timestamp contract and checking word accuracy against the current engine. [faster-whisper benchmark methodology](https://github.com/SYSTRAN/faster-whisper#benchmark) · [CTranslate2 performance](https://opennmt.net/CTranslate2/performance.html) · [whisper.cpp Apple Silicon support](https://github.com/ggml-org/whisper.cpp#quick-start)
4. **Reduce secondary I/O after profiling real media.** Hash direct downloads as bytes are written and keep local hashing and extractor-managed hashing where a separate pass is required. Sample decode progress before constructing events. If export is measurable on long jobs, stream JSON into its staging file and reuse subtitle cues for SRT/VTT. Test unchanged provenance, output equivalence, cancellation, and no-clobber publication.
5. **Use process isolation for hard limits.** Keep the current CLI orchestration synchronous for one job. A supervisor with bounded worker processes is appropriate if a future mode needs a strict memory ceiling, a hard cancellation deadline, or isolation from a native crash. Budget model memory per worker. A Python thread and a timeout on waiting for it do not stop a native inference call. [Python futures cancellation](https://docs.python.org/3.12/library/concurrent.futures.html#concurrent.futures.Future.cancel)

## Memory retention audit

Two offline soak runs invoked the CLI 12 and 16 times in one Python process, using the same public recording and cached CPU model. Each call loaded its own model. Measurements were taken after garbage collection; the first run also used tracemalloc. All watched Whisper model objects and PCM arrays became unreachable after each completed job. The work directory was empty following successes and the missing-file and corrupt-audio failures checked in the second run.

- In the 12-run probe, Python-traced memory stayed between 25.70 and 25.72 MiB after the first job. Current RSS moved from 574 MiB after job one to 609–613 MiB near the end. In the 16-run probe without tracemalloc, sampled RSS was 562, 660, 716 and 705 MiB after jobs 1, 5, 10 and 16. These runs show warm-up and retained resident memory, with no steady increase across the later samples.
- The installed faster-whisper VAD cache held one Silero session across 16 jobs. Python thread count settled at two, with the main thread and tqdm's monitor. The CLI heartbeat threads exited. Descriptor inspection showed library/system resources including ONNX Runtime and macOS cache databases, plus pipes and a semaphore. There was no accumulating set of handles to input audio, generated transcripts or per-job temporary files in the sampled runs.
- Apple's native heap scanner reported zero leaked blocks in a plain Python control. Importing `tokenizers` 0.23.3 by itself reported seven blocks totaling 1,344 bytes, with stacks in PyO3 type initialization. A single transcription and three sequential transcriptions reported the same seven blocks and byte total. This is an import-time finding in the observed dependency build. It did not grow with transcription count.

These runs cover short local CPU jobs on macOS. GPU allocation behavior, live platform jobs and multi-hour recordings require different workloads. Profile the remaining model, feature and export memory on multi-hour recordings. [tracemalloc](https://docs.python.org/3.12/library/tracemalloc.html) · [Silero cache source](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/vad.py)

## Bounded-window implementation check

On the same Mac, an offline 265-second WAV with four 11-second speech excerpts took 19.54 seconds and peaked at 1,299 MiB before windowing. The default windowed path took 15.83 seconds and peaked at 1,249 MiB. It used three windows and produced words in all four excerpts. The original run produced 88 words and the windowed run produced 87, so the outputs differed. A separate 140–156 second clip retained timestamps around 142–152 seconds. These are individual runs on sparse speech with cached Whisper small weights. They are not a broad speech-quality or performance benchmark.

The 66-second dense speech fixture peaked at 1,349 MiB with a 20-second window, down from 1,548 MiB in the earlier whole-input run. It took 26.50 seconds versus 25.06 seconds and produced 131 words versus 132. Smaller windows lowered memory for this input and changed some recognition output.

A one-hour sparse WAV with speech at six positions used 31 windows and produced all four export formats in 12.96 seconds, peaking at 1,066 MiB. Timed words appeared in all six intended intervals. The fixture was mostly digital silence. Use a dense long recording to estimate inference time for sustained speech.

A 120-second core and up to four seconds of context bound the raw float32 array to about 7.6 MiB per model call. Process RAM also includes model, features, Python, and the accumulated transcript. Temporary PCM on disk still scales with source duration. The overlap strategy is motivated by published long-form segmentation work. The CLI selects cuts from local signal energy and applies its own timestamp ownership rule. [WhisperX paper](https://arxiv.org/abs/2303.00747)
