# Video-link transcription: research and project specification

Researched 12 December 2026. This is a research-stage project; no working application or accuracy benchmark has been implemented yet.

Implementation update: the CLI uses local audio recognition by default for YouTube, local files, Twitch and direct URLs. Existing YouTube captions can be retrieved with `--youtube-captions`. The opening text describes the original research stage. Current instructions/results: [CLI_GUIDE.md](CLI_GUIDE.md), [YouTube research](docs/YOUTUBE_TRANSCRIPTS.md), [engine recommendations](docs/FREE_TRANSCRIPTION_ENGINES.md).

## Recommendation

Build an audio-first transcription application for completed YouTube videos, Twitch VODs, and Twitch clips. Download accessible audio, analyze speech activity, transcribe it, align words to the original timeline, and present an editable transcript with playback and subtitle exports.

Updated scope: direct video and audio uploads are primary submission options alongside links. See [INPUTS.md](INPUTS.md). The deeper audio optimization research and newer candidate engines are documented in [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md).

Start with a provider interface rather than tying the product to one engine. Evaluate **WhisperX** as the precision-oriented engine, **faster-whisper** as a simpler local baseline, and **Deepgram Nova-3** as a hosted alternative. Choose the default after testing representative recordings. Documentation establishes capabilities, not which engine will be most accurate for the user's material.

## Findings from primary sources

| Component | Verified capability | Implication |
| --- | --- | --- |
| yt-dlp | Lists YouTube and Twitch extractors; recommends FFmpeg/ffprobe and requires its EJS component plus a supported JavaScript runtime for full YouTube support | Suitable ingestion candidate, with maintenance and explicit download failures |
| faster-whisper | Supports CPU/GPU inference, word timestamps, and Silero voice activity detection | Useful local baseline and CPU fallback |
| WhisperX | Combines speech recognition, voice activity detection, phoneme alignment, and optional speaker diarization | Strong candidate when precise word timing matters |
| Deepgram | Prerecorded responses include word start/end times and confidence; Nova batch models support speaker labels | Simplifies hosted transcription without managing local inference hardware |
| YouTube captions API | Caption download requires OAuth authorization from someone permitted to edit the captions | Cannot serve as the general transcript source for arbitrary public links |
| Twitch Videos API | Supplies video metadata and can expose muted intervals; muted_segments is always null with an app access token | Missing metadata does not prove audio is intact |

Sources: [yt-dlp documentation](https://github.com/yt-dlp/yt-dlp), [supported sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [WhisperX](https://github.com/m-bain/whisperX), [Deepgram prerecorded transcription](https://developers.deepgram.com/docs/pre-recorded-audio), [Deepgram diarization](https://developers.deepgram.com/docs/diarization), [YouTube captions](https://developers.google.com/youtube/data/guides/implementation/captions?hl=en), [Twitch video reference](https://dev.twitch.tv/docs/api/reference/videos).

WhisperX explicitly documents weak handling of overlapping speech, imperfect speaker attribution, language-specific alignment requirements, and some words that cannot be aligned. Preserve those words with unknown word timing and usable segment timing; do not fabricate precise boundaries. Speaker labels indicate voice clusters, not verified identities. [WhisperX limitations](https://github.com/m-bain/whisperX#limitations-%EF%B8%8F)

OpenAI is another candidate, but its current documentation differentiates transcription, diarization, and timestamp capabilities by model. It lists a 25 MB transcription upload limit. Check the selected model's current output contract and lifecycle before implementation rather than assuming every transcription model provides word timestamps. [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)

## Proposed audio pipeline

These are design decisions to validate, rather than claims of measured accuracy.

1. **Inspect the source.** Validate the platform and video ID, fetch metadata, reject playlists and active livestreams for the first version, and enforce configurable duration and download-size limits.
2. **Acquire audio.** Use yt-dlp for accessible source media. Preserve the original downloaded audio; avoid unnecessary lossy re-encoding. Offer a local media upload when link extraction fails. A platform watch-page URL is not a direct audio URL suitable for a speech API.
3. **Analyze the signal.** Use ffprobe for duration, channels, codec, and sample rate. Derive waveform peaks and flag silence, clipping, and unusually low levels. Distinguish measured silence from confirmed platform muting.
4. **Prepare inference audio.** Decode to the engine's required format. Retain separate channels when useful; do not automatically destroy channel separation. Keep the source timeline intact.
5. **Detect speech.** Use voice activity detection to identify likely speech. Maintain an explicit mapping from processed intervals to original timestamps. Silence filtering must never shift the exported transcript timeline.
6. **Transcribe.** Support language selection, automatic detection where available, and a glossary of names or technical terms. Keep recognized speech in its original language by default.
7. **Align words.** With WhisperX, use the supported language's alignment model. If unavailable, fall back explicitly to segment timing or another engine, exposing the timing method in the result.
8. **Assign speakers optionally.** Use diarization when requested. Store unknown and overlapping speaker cases without forcing a confident identity. Reconcile speaker labels across chunks or run diarization across the recording; chunk-local speaker IDs are not globally reliable.
9. **Review and export.** Display synchronized playback, searchable/editable segments, a waveform, and uncertain intervals. Export TXT, JSON, SRT, and WebVTT. Keep the original machine transcript alongside edits.

Keep noise reduction and voice/music separation optional experiments. Compare the original and processed audio on difficult clips before adopting either; retain the original for review. Do not use a language model to rewrite a verbatim transcript silently. Summaries and chapters can be later, separate outputs grounded in transcript timestamps.

## Engine comparison

| Option | Why evaluate it | Tradeoff |
| --- | --- | --- |
| WhisperX | Explicit alignment stage, local processing, optional speaker labels | More dependencies, alignment language coverage, model downloads and hardware requirements |
| faster-whisper | Simpler local baseline, CPU mode, integrated speech filtering | Word timing needs direct evaluation against forced alignment; speakers require a separate component |
| Deepgram Nova-3 | Hosted word timing, confidence, speaker labels | API credentials, external audio processing, usage charges and request limits |

No universal accuracy, processing speed, or dollar cost is established by this research. Benchmark on the target hardware and languages. Local processing has compute/storage costs; hosted processing has billable usage. Record cost per audio hour including retries, optional stages, and retention before choosing deployment defaults.

## Application architecture

Proposed stack:

- **React + TypeScript frontend:** link, video-upload and audio-upload entry, source preview, job progress, player/waveform, transcript editor, exports.
- **Python FastAPI backend:** source validation, job API, transcript storage and export generation.
- **Separate Python worker:** yt-dlp, FFmpeg, inference, alignment, optional diarization. Long recordings must not run inside an HTTP request.
- **SQLite and a durable job table initially:** single-machine deployment, stage checkpoints, leases, bounded retries and recovery after restart. Move to PostgreSQL and a dedicated queue when multiple workers are needed.
- **Filesystem media storage initially:** per-job directories, configurable retention and a delete action. Use object storage for a hosted deployment.

Keep the engine behind a common contract: transcribe(audio, language, glossary, speakers) returns segments, optional word times, speaker labels, language information, quality indicators, and engine metadata. Values missing from an engine remain null; confidence scores from different engines must not be treated as directly comparable.

Suggested job lifecycle:

`queued → inspecting → downloading → analyzing → transcribing → aligning → diarizing → exporting → completed`

Optional stages are skipped explicitly. Jobs can also fail or be cancelled. Persist stage completion and partial outputs so a failed export does not require retranscribing an entire stream.

Suggested endpoints: `POST /jobs` for links, `POST /jobs/upload` for audio/video multipart submission, `GET /jobs/{id}`, `GET /jobs/{id}/transcript`, `PATCH /jobs/{id}/transcript`, `GET /jobs/{id}/exports/{format}`, `POST /jobs/{id}/cancel`, and `DELETE /jobs/{id}`.

For long recordings, use speech-aware chunks with small overlaps, preserve absolute offsets, and remove duplicate words at chunk joins. Store which intervals were actually completed. Never describe a partial result as a complete transcript.

## First version scope

- One completed YouTube video, Twitch VOD, or Twitch clip per job.
- Direct audio and video uploads as primary input options, also usable when link extraction fails.
- Timestamped sentence segments and word times where supported.
- Speech detection, waveform, and audio quality flags.
- Optional speaker labels, language selection, and glossary.
- Progress, cancellation, useful failures, restart recovery.
- Playback that jumps to selected transcript timestamps.
- Transcript editing and TXT/JSON/SRT/WebVTT exports.

Defer active livestream capture, frame analysis, automatic highlight generation, and summaries until transcription quality is established. Audio analysis here means speech recognition, speech activity, timing, optional speakers, and signal-quality checks. Sound-event labels such as laughter or applause require an additional evaluated capability.

## Reliability boundaries

Link support is conditional on source availability and authorized access. Private, deleted, restricted, or expired media may be unavailable. Platform extraction changes can break ingestion independently of transcription. Use media the user is entitled to process; do not implement access-control bypasses.

Allow only supported platform hosts and canonical video identifiers. Run extraction in an isolated worker with restricted egress, blocking private-network destinations and redirects to them. Invoke subprocesses with argument lists, bounded resources and timeouts. Keep API keys server-side and redact credentials from errors.

Muted or missing audio cannot be recovered by transcription. Represent those intervals clearly. Test music, game audio, overlapping voices, accents, and code-switching rather than assuming clean-podcast performance transfers to streams.

## Evaluation before choosing the default engine

Prepare authorized clips with manually checked reference transcripts and word boundaries: clean speech, speech over music/game sounds, multiple speakers, interruptions, silence, clipping, accents, target languages, and code-switching. Include a long VOD with checks near the beginning, middle, end, and chunk joins.

Measure:

- Word error rate, with documented text normalization and per-language results.
- Median and 95th-percentile word-boundary error on aligned reference words, plus the fraction of words without timing.
- Speaker diarization error on manually labeled samples, reporting overlap handling.
- Hallucinated words during silence/music and missed speech duration.
- Runtime per audio hour, peak RAM/VRAM, download time and actual cost.
- Restart recovery, cancellation, partial-failure behavior, and export playback synchronization.

Set acceptance thresholds after collecting the baseline. Sub-second timestamp precision is a goal to measure, not a guarantee. Confirm desired languages, typical video duration, available hardware, and whether cloud processing is acceptable before finalizing deployment.

## Implementation order

1. Build an audio-upload transcription spike and compare engines on the reference clips.
2. Add URL ingestion for the three source types and clear extraction failures.
3. Add durable jobs, signal analysis, original-timeline mapping and exports.
4. Build synchronized review/editing and optional speakers.
5. Test multi-hour recordings, recovery, retention and resource limits.

No audio has been transcribed during this research. Engine ranking and ingestion reliability remain untested.
