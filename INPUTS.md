# Submission and timestamped output specification

CLI update: local audio/video paths, file URLs and online media ingestion are implemented. YouTube transcribes audio locally by default. Use `--youtube-captions` to retrieve an existing track. Outputs identify their generation method. Upload UI/API items below remain planning. See [CLI_GUIDE.md](CLI_GUIDE.md) and [YouTube behavior](docs/YOUTUBE_TRANSCRIPTS.md).

For current setup and available controls see the [web guide](docs/WEB_GUIDE.md).

## Three primary submission options

| Option | User supplies | Processing |
| --- | --- | --- |
| Paste link | [Supported social video](CLI_GUIDE.md#social-video-links), Twitch VOD, clip or direct media URL | Retrieve accessible audio and source metadata |
| Upload video | Proposed formats: MP4, MOV, MKV, WebM | Inspect tracks, select audio, extract it and retain video for synchronized review |
| Upload audio | Proposed formats: MP3, WAV, M4A, FLAC, OGG, Opus | Inspect/decode audio and provide waveform/audio review |

Format support is conditional on the deployed FFmpeg decoder build and the actual codec inside each container. Validate media by probing it, not by trusting a filename or browser MIME type. Reject unsupported/corrupt files and videos without audio with actionable errors.

All inputs use the same audio analysis, recognition, alignment and export pipeline. Uploads are usable without a social platform account. Offer file selection and drag/drop. Display transfer progress separately from transcription progress.

## Shared settings

- Language: automatic where supported or a specific language; allow expected-language hints for a supporting engine.
- Audio track: show available video tracks and choose one; inspect before transcription.
- Optional speaker labels and approximate speaker count where supported.
- Optional glossary for names and technical terms.
- Whole file by default; optional start/end range, preserving original-file timestamp offsets.
- Timestamped sentence transcript by default, word timestamps where supported, and TXT/JSON/SRT/WebVTT exports.

Before starting, show detected duration, selected track, engine, cloud/local processing destination and applicable limits. Proposed initial limits: one file, at most 2 GiB and four hours per job, configurable and subject to measured capacity. Enforce limits while receiving bytes and after probing duration. These are product targets, not validated processing capacity or third-party API limits.

## Backend submission contract

`POST /jobs`: JSON containing `source_type: "link"`, `url`, and processing options.

`POST /jobs/upload`: streamed multipart containing `file` and JSON `options`. The server detects audio versus video and allocates a random per-job path. Return `202 Accepted` with `job_id` and a status URL after a complete upload is durably stored. Partial uploads are not valid jobs. Reject oversize uploads with `413` and unsupported media with `415`. Probe errors surface as structured validation failures or a failed inspection stage.

Upload jobs proceed through `uploading → queued → inspecting → analyzing → transcribing → aligning → optional diarizing → exporting → completed`; link jobs use `downloading` rather than `uploading`. Extraction/decoding happens as needed. A reconnect can resume status polling; resumable byte upload requires a separate protocol and is deferred.

Store a content hash and processing-options fingerprint for reusable results within the same user's storage. Keep original display names only as metadata. Uploads use bounded buffers and storage quotas. Clean incomplete uploads, support cancellation, and delete original/derived media with the job according to retention settings.

## Output contract

JSON contains `source`, `duration_seconds`, `selected_audio_track`, `language`, `engine`, `segments`, `words`, `quality_flags`, `coverage_intervals`, and `complete`. Segment/word timing uses seconds. Each timed item includes its timing method; confidence and speaker are nullable. Record alignment status and preserve speaker uncertainty.

Illustrative display only, not generated transcription:

```text
[00:00:12.400 – 00:00:16.900] Speaker 1: Welcome to today's discussion.
```

Clicking the segment seeks video or audio to its source timestamp. Audio uploads get the same timestamp navigation without a video player. TXT includes timestamps by default; JSON preserves precise offsets and metadata. Subtitle exports use the same source timeline, with SRT comma milliseconds and WebVTT dot milliseconds.

## Acceptance checks

1. Submit a link, an audio file and a video file; each produces real transcript segments and subtitle exports.
2. Check selected-track behavior for multi-track video; reject silent-track/no-audio errors clearly.
3. Verify timings after a long silence, at a chunk join, at the end of a long recording, and with nonzero audio-stream start offset.
4. Test corrupt media, misleading extensions, file-size limits, cancellation and insufficient storage.
5. Verify that uncertain words, missing audio and failed intervals remain visible and that partial output is labeled.
6. Edit a segment and verify stale word timings are marked for realignment.
7. Ensure files cannot escape their job directories and that deletion removes derived artifacts too.
