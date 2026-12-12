# Version 0.1 validation

Validated 12 December 2026 on this workspace's Apple Silicon Mac with Python 3.12.16.

## Actual inference

The user-supplied YouTube video `M403FJRHH34` was downloaded and its audio transcribed locally with the `small` model, English selected, speech detection enabled and CPU int8 requested. The engine reported `int8_float32` as its actual compute type.

The final full-audio test produced 501 segments and 3,999 words from 3,975.472 seconds of audio. All four formats were generated. The observed run took about 207.5 seconds including retrieval/decoding/model loading; this is one run on this machine, not a performance guarantee. Seven words had zero-duration timing and the result carries a review warning.

The opening text broadly follows the supplied reference and the “Glittering occasion” passage begins at 28 seconds, consistent with its reference anchor. This is a spot check, not a word-error-rate or timestamp-accuracy benchmark. Some recognition errors remain, especially names and phrases over game/crowd audio. Separate forced alignment is not implemented.

Additional actual inference checks:

- A 75-second WAV excerpt from the same source: 6 segments, four export formats.
- A generated MP4 with black video frames and the excerpt's audio encoded as AAC: 7 segments, four exports. The video frames are a test fixture, not the original football video.
- A direct HTTPS download of whisper.cpp's public 11-second `samples/jfk.wav`: one speech segment and four exports. This also exercised validated-IP HTTPS with hostname verification.
- A terminal-attached local run: completion feedback and output paths remained visible after the live progress display stopped.
- A local run after the naming update: all four exports shared a timestamp/source/run stem, JSON schema 1.1 recorded source/run identities, and JSON progress parsed successfully.

The full verified YouTube result was subsequently re-exported with the new naming convention. Its JSON explicitly records `run.operation: "reexport"` and the earlier export filename. This updates export identity and format without claiming another audio inference run. Older test outputs remain ignored by Git.

## Automated verification

- 54 tests passed, including real local HTTP retrieval, generated audio/video decoding, delayed audio-track offsets, limits, URL/redirect validation, timeline checks, output protection, naming/provenance, PCM handoff, safe errors and feedback modes.
- Ruff lint and formatting checks passed.
- JSON feedback from the actual local-video test parsed line by line, including completion and warnings. Native import-time diagnostic chatter is captured before provider logging controls become available.
- Git ignore checks confirmed default/common output folders and generated transcript names inside custom directories are ignored. No generated outputs were tracked.

The HTTP integration test requires loopback socket permission in a restricted execution environment. Generated-media unit tests do not substitute for the real inference checks above.

## Dependencies

The current stable resolution in `uv.lock` includes faster-whisper 1.2.1, PyAV 19.1.0, NumPy 2.5.5, Rich 15.0.0 and yt-dlp 2026.12.6. A pip-audit scan of the 37 applicable locked runtime packages reported no known vulnerabilities and no skipped packages. This is a point-in-time advisory check, not proof of security. Development-only dependencies were outside that runtime scan.

An actual inference test caught faster-whisper's obsolete PyAV file-reader argument. The adapter now passes canonical PCM arrays through the documented recognition interface, keeping the current PyAV release. A regression test verifies that the provider receives a float32 waveform rather than using its incompatible file decoder.

## Not yet validated or implemented

Twitch extraction is implemented through yt-dlp but was not tested against an actual Twitch recording. No general multilingual/code-switching benchmark, speaker diarization, forced alignment, sound-event recognition, live-stream capture, public API, upload UI, resume mechanism or isolated worker has been implemented. Long-waveform inference still requires substantial memory. Consult [SECURITY.md](SECURITY.md) before adapting the CLI for remote users.

## Extraction-error regression

A reported failure for YouTube video `hz1_UhKSKGQ` was investigated on the same date. The video was accessible and the initial network-enabled run downloaded 179 seconds of audio, completed local inference and generated four exports. A network-restricted run reproduced a DNS failure; this observation does not establish the network conditions of the user's original command.

The caption-first CLI was verified on both supplied links. The song returned 62 automatic caption cues and the studio tour returned 798 provided caption cues. Both produced four formats with the appropriate filename method. A separate `--audio-only --no-vad` CLI run on the song produced 35 local recognition segments, with download size and speed in JSON progress and no caption-probe event. [YouTube tests and measured audio results](YOUTUBE_TRANSCRIPTS.md)

The adapter now classifies nested typed causes and recognized upstream reports without exposing raw error text. Missing JavaScript runtimes are checked before YouTube requests; Twitch does not acquire that requirement. DNS, timeout, certificate, access/sign-in, rate-limit and format failures have separate safe messages. A generic fallback remains for unknown causes. Twenty additional regression cases cover these paths and credential non-disclosure.
