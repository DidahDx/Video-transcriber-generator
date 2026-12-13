# YouTube audio transcription, captions and provenance

Updated 12 December 2026. This document separates what YouTube publishes about captions, what this CLI retrieves, and what the local audio tests actually show.

## How YouTube creates captions

YouTube has creator-provided caption tracks and automatic tracks generated from audio by machine-learning speech recognition. Creators can upload captions, edit them or provide words for synchronization. A non-ASR track is not proof that a human checked every word. YouTube warns that accents, mispronunciations, noise and overlapping speakers can affect automatic captions, and that processing or unavailable language support can delay/prevent them. [YouTube automatic captions](https://support.google.com/youtube/answer/6373554), [creator caption workflows](https://blog.youtube/news-and-events/caption-my-youtube-videos/)

Google's **10 December 2026** announcement says Gemini Transcribe 1 is available on YouTube for automatic captions, including Shorts. This is a current platform announcement, not evidence that every older track or a particular supplied video's existing captions came from that exact model revision. Caption metadata used by this CLI does not identify the underlying model, so `generation.provider_model` stays null. Invoking a Google model API is different from retrieving an existing caption track; the CLI adds no paid Google transcription API. [Google announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1/)

English automatic captions can include expressive sound/environment labels. The supplied `[music]`, `[singing]` and `[applause]` text may come from a captioning workflow rather than a plain speech recognizer. Preserving a retrieved label does not mean this CLI independently detected that sound. [YouTube captioning guidance](https://support.google.com/youtube/answer/6373554)

## CLI selection order

A YouTube link runs local audio recognition by default. Existing scripts can use `--audio-only` to request the same mode explicitly. Use `--youtube-captions` to retrieve an existing caption track.

Caption mode uses this selection order:

1. Check available original caption tracks.
2. Prefer a non-ASR track in the requested or native language, then an automatic track in that language.
3. If no language was explicitly requested and no preferred-language track works, consider another original-language track.
4. Retrieve supported JSON3/WebVTT cues and validate their timing.
5. If no usable caption payload can be retrieved, report `YOUTUBE_CAPTIONS_UNAVAILABLE`. Run the default command for local recognition.

Caption mode excludes auto-translated tracks. `--language en` selects English-compatible captions in caption mode and sets the language for recognition in audio mode. Browser and automated access can differ. Replace `VIDEO_ID` with the ID from your YouTube link.

```bash
# Default local audio transcription
transcribe "https://www.youtube.com/watch?v=VIDEO_ID" --language en

# Retrieve existing YouTube captions
transcribe "https://www.youtube.com/watch?v=VIDEO_ID" --youtube-captions --language en

# Local audio transcription with speech filtering disabled
transcribe "https://www.youtube.com/watch?v=VIDEO_ID" --no-vad --language en
```

Local files, direct media URLs and Twitch use audio recognition. Caption-only runs use provider cue timestamps and skip audio acquisition and model inference.

## How the output identifies its source

Every new filename contains one method token:

| Token | Meaning |
| --- | --- |
| `youtube-captions` | Retrieved YouTube non-ASR/provided caption track |
| `youtube-auto-captions` | Retrieved YouTube automatic captions |
| `audio-asr` | Local audio recognition pipeline |

Example:

```text
transcript_20261212T140506Z_youtube_VIDEO_ID_youtube-auto-captions_r0123456789ab.json
```

The JSON schema includes `generation.method`, `audio_transcribed`, selection details and caption metadata where applicable. TXT has a generation header. WebVTT has a standard `NOTE` metadata block. SRT keeps valid cue syntax and identifies the method in its filename; request JSON alongside it for detailed provenance. No fake spoken subtitle is inserted as a metadata label.

Caption timing comes from platform cues. Missing word boundaries stay missing; caption cues are not described as forced-aligned local word timing. For caption-only runs, audio analysis is marked false, raw media `source.sha256` is null, and `caption_sha256` identifies the retrieved caption bytes. A caption hash must not be treated as a video/audio content hash.

The official YouTube caption-download API requires OAuth authorization with permission to edit the video's captions. This CLI uses yt-dlp's public metadata/retrieval capabilities instead; that path has platform/network limits and is not equivalent to the official owner-authorized API. [YouTube Data API caption guide](https://developers.google.com/youtube/data/guides/implementation/captions?hl=en)

## Why local audio recognition struggled with the song

The user later supplied corrected, untimed lyrics. A separate comparison using those words and an assisted recognition trial is recorded in [Improving song transcripts](SONG_LYRICS.md).

The speech and music benchmark videos were downloaded and tested against the supplied reference text using the same cached `small` Whisper checkpoint. The reference wording/timestamps have not been independently verified, and sound labels were excluded from text scores.

| Case / audio configuration | Timed anchors matched | Reference WER |
| --- | --- | --- |
| Song, speech filtering on | 0/7 | 90.8% |
| Song, filtering off | 7/7 | 30.4% |
| Spoken audio, filtering on | 7/7 | 2.43% |
| Spoken audio, filtering off | 7/7 | 2.37% |

Speech detection retained **23.008 seconds out of 178.771 seconds** of the song in this configuration. This directly explains much of the missing lyric coverage. The file itself was retrieved; download success was a separate question. Disabling filtering recovers coverage but does not establish accurate lyrics—model limitations and reference wording differences remain.

The comparison also exposed coarse segment bounds that ended before an emitted word. The adapter now preserves `provider_start`/`provider_end`, derives a containing segment envelope and leaves word times intact. It still rejects invalid ordering, negative/non-finite times and boundaries beyond the recording. This repairs a false rejection without claiming a new acoustic alignment pass.

DNS restrictions can separately prevent retrieval; access/rate limits can block either captions or audio. These are transport failures, not evidence that a recognition model cannot understand the recording. Keep all three issues distinct: transport, vocal coverage and timing representation.

For these cases, different configurations are already necessary. A second recognizer remains an option for better lyric accuracy, not a prerequisite for retrieving existing YouTube captions. See [free-engine research](FREE_TRANSCRIPTION_ENGINES.md) and [reference tests](REFERENCE_AUDIO_TESTS.md).
