# Transcript filenames and later retrieval

## Naming convention

Every CLI run generates a stem with this structure:

```text
transcript_<UTC-run-start>_<source>_<source-id>_<generation-method>[_<label>]_r<run-token>
```

Illustrative filenames:

```text
transcript_20261212T140506Z_youtube_VIDEO_ID_youtube-auto-captions_r0123456789ab.json
transcript_20261212T140506Z_twitch_123456789_audio-asr_r0123456789ab.srt
transcript_20261212T140506Z_local_team-meeting_audio-asr_r0123456789ab.txt
```

All output formats from a run share the same stem. The date/time is UTC, explicitly marked `Z`, with year/month/day first for lexical sorting. It records when the run began, not a timestamp within the recording or the video's publication date. The short token comes from a UUID and distinguishes runs started in the same second. Existing-file protection remains the final collision safeguard.

YouTube, Twitch and TikTok identifiers come from extractor metadata, not a guessed title. Local files use a sanitized filename stem; direct HTTP files use `url` and their filename stem. IDs keep their case. Optional `--name interview` adds a label without replacing source identity or timestamp. Each new run normally creates new files, so ordinary reruns do not need `--overwrite`.

Components use ASCII letters/numbers, hyphens and underscores. Spaces and punctuation are normalized; long components get a deterministic short hash suffix so truncation does not silently conflate different names. Non-Latin-only components get a `media-<hash>` fallback; full original names remain in JSON. Prefixing with `transcript_` also prevents a bare reserved device name from becoming the filename. Keep output directories reasonably short, since complete filesystem path limits still vary.

## Find and compare results later

```bash
# Find one YouTube video's runs
ls transcripts/*_youtube_VIDEO_ID_*.json

# Find local-file transcripts
ls transcripts/*_local_*.txt
```

For reliable indexing, use JSON metadata instead of trying to parse every filename:

- `source.provider`: `youtube`, `twitch`, `tiktok`, `local` or `url`.
- `source.id`: original platform ID or local/direct filename stem.
- `source.name`, `source.title`, `source.location`: source description, with URL query credentials removed.
- `source.sha256`: full input-media hash when media was retrieved; null for caption-only runs.
- `source.caption_sha256`: caption-payload hash, distinct from video/audio identity.
- `run.id`: full UUID; the filename contains a shortened token.
- `run.started_at`: timezone-explicit UTC timestamp.
- `run.output_stem`: shared stem for related exports.
- `run.manifest_filename`: filename of the completion manifest.
- `run.label`: the optional original label.
- `engine`: exact model provenance and recognition settings for comparing runs.
- `speech_outcome`: machine-readable recognition status, reason and segment count.
- `generation`: `audio-asr`, `text-aligned`, `youtube-captions` or `youtube-auto-captions`, plus source-selection details. TXT/VTT include metadata; SRT retains normal cue syntax and identifies the method in its filename.

Use `run.id` to link formats, `source.provider` + `source.id` to group platform recordings, and `source.sha256` to compare the exact input bytes. A source URL alone can change or expire. This version does not maintain a searchable database or global index.

## Export completion

Each run publishes a JSON `<stem>.manifest` after publishing all requested exports. It includes the run ID, generation method, speech outcome, model provenance and an entry per requested format with a filename, byte count and SHA-256. Use it to verify a bundle even when the run did not request transcript JSON. Stdout continues to list the requested export paths, one per line.

Use a manifest from a trusted directory. A missing marker means completion is unconfirmed. Check the files listed inside it, especially if exports can be moved, replaced or deleted. A process killed during publication may leave temporary files or a same-stem lock behind. A new CLI invocation generates a fresh stem.

## Git exclusions

The repository ignores `transcripts/`, `output/`, `outputs/`, `results/` and `test-results/`. Generated `transcript_*.txt`, `.json`, `.srt`, `.vtt` and `.manifest` files, bundle locks and staging files are also ignored in custom directories inside this repository. Model/media caches remain under ignored `.cache/`.

The CLI does not edit another repository's ignore rules. Previously tracked files would need an explicit untracking operation; none of this project's generated transcript outputs were tracked during implementation.

## Research and decisions

Researched 12 December 2026. Preservation guidance favors descriptive names, a documented consistent pattern, sortable dates and relationships that remain understandable when files move. These principles informed the source/date/run convention; the exact prefix and UUID token are project choices. [Smithsonian naming guidance hosted by the U.S. National Archives](https://www.archives.gov/files/preservation/formats/pdf/naming-and-organizing-files.pdf), [Princeton records management](https://records.princeton.edu/records-management-manual/file-naming-conventions-version-control)

Windows reserves characters such as colons/slashes and some device names; avoiding them helps portability. This is why display-style `14:05:06` is stored as `140506Z` in a filename. [Microsoft filename rules](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)

Long descriptive video titles are retained as metadata rather than the main identifier because titles can change and create unwieldy paths. The content hash and full run metadata carry detail that does not belong in every filename.
