# Video Transcript Generator

Turn interviews, voice notes, meetings, and videos into timestamped transcripts and subtitles. Use the command line for scripts and repeatable runs, or open the local web app to play audio alongside its transcript.

By default, speech recognition runs on your computer with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Local transcription requires no API key or per-minute fee. After setup and the first model download, you can transcribe local files offline.

[Paste a public video link](CLI_GUIDE.md#social-video-links) from YouTube, Twitch, TikTok, Facebook, Instagram, Reddit, X (Twitter), LinkedIn, Snapchat, Pinterest, Douyin, Weibo and Bilibili. The app strips tracking tags before requesting the video. Use full post links when possible. Short links still reveal their share code to the service.

![Video Transcriber home screen with source options, export formats, and a timestamped transcript preview](docs/images/homepage.png)

## Setup

[Download the project from GitHub](https://github.com/DidahDx/Video-transcriber-generator), install [uv](https://docs.astral.sh/uv/getting-started/installation/), and run these commands from the project folder. This installs Python 3.12 and the dependencies pinned in `uv.lock` for both interfaces.

```sh
uv python install 3.12
uv sync --locked --no-dev --inexact --python 3.12
```

For a guided launcher, platform requirements, and setup troubleshooting, see the [web setup guide](docs/WEB_SETUP.md). A first transcription with an uncached model downloads its weights separately.

## Optional provider key storage

[Manage provider keys](CLI_GUIDE.md#manage-provider-keys) with a hidden terminal prompt. Check a profile under **Settings → Provider keys** in the local website. Saving a key does not enable online transcription. For optional online recognition, [use Gemini Transcribe 1](CLI_GUIDE.md#use-gemini-transcribe-1) or choose **Recognition service → Online · Gemini Transcribe 1** in the website. Review the estimated cost and approve each upload. Paid projects can incur charges.

## Use with an AI assistant

Open this project in Codex and try `$transcribe-media` with a local recording. Choose your assistant model in your host and the speech model separately. The skill checks exported files before reporting success.

See [skill setup, other supported discovery paths and privacy controls](docs/AGENT_SKILL.md).

## Transcribe audio from the CLI

Replace the example filenames with your own. Quote paths with spaces.

```sh
uv run --no-sync transcribe "recording.wav"
```

This creates TXT, JSON, SRT, and WebVTT exports in `transcripts/` by default. The CLI prints the generated paths.

### Common audio commands

```sh
# Write a text transcript and subtitles for an MP3.
uv run --no-sync transcribe "interview.mp3" --formats txt,srt

# Choose a lighter model and specify the spoken language.
uv run --no-sync transcribe "conversation.m4a" --model small --language sw

# Transcribe only seconds 30 through 60, keeping the recording's clock.
uv run --no-sync transcribe "meeting.wav" --start-seconds 30 --end-seconds 60 --formats json,srt

# Use the second audio track in a video. Track numbering starts at zero.
uv run --no-sync transcribe "recording.mp4" --audio-stream 1

# Use Song mode to keep singing outside detected speech.
uv run --no-sync transcribe "song.flac" --song
```

Omit `--language` for automatic detection. Try `--reduce-rumble` for low-frequency noise or `--name interview` to add a label to the output filenames. Song transcription can miss or mishear lyrics over music. If you already have English lyrics, see the [supplied-text alignment instructions](CLI_GUIDE.md#forced-alignment-and-subtitle-checks).

### Transcribe audio from a link

```sh
uv run --no-sync transcribe "https://example.com/recording.mp3"
uv run --no-sync transcribe "https://www.youtube.com/watch?v=VIDEO_ID"
uv run --no-sync transcribe "https://www.twitch.tv/videos/VOD_ID"
uv run --no-sync transcribe "https://www.tiktok.com/@USERNAME/video/VIDEO_ID"
```

Replace the URLs with a direct media file or a completed recording you can access. The app retrieves the audio and runs recognition locally. Online sources require internet access. For YouTube audio extraction, install Node.js or Deno and make it available on your PATH. [Node.js downloads](https://nodejs.org/en/download) · [Deno installation](https://docs.deno.com/runtime/getting_started/installation/) · [CLI troubleshooting](CLI_GUIDE.md#common-fixes)

For all options, run `uv run --no-sync transcribe --help`. See the [full CLI guide](CLI_GUIDE.md) for a public test recording, file URLs, audio settings, export verification, and troubleshooting.

## Use the local web app

Start the server from the project folder after setup.

```sh
uv run --no-sync python -m transcriber.web
```

1. Open the address printed in the terminal, usually `http://127.0.0.1:8765`.
2. Choose **File** to upload an audio or video file, **Link** to paste a URL, or **Local path** to read from the project's `imports/` folder.
3. Choose **Speech** or **Song**, select your export formats, and click **Transcribe**.
4. In **Transcript preview**, play or seek through the audio and save the exports. Use **Verify and re-export** to verify a bundle or create new formats from transcript JSON.

Keep the terminal open while you use the app. Press **Ctrl+C** there to stop the server. See the [full web guide](docs/WEB_GUIDE.md) for playback, model downloads, offline launch, and advanced settings.

## Speech models and offline use

The CLI and web app share `.cache/models/` by default. Both use multilingual Whisper `medium` unless you select another model.

| Model name | When to try it | Weights used by faster-whisper |
| --- | --- | --- |
| `small` | A lighter first run on CPU | [Whisper Small](https://huggingface.co/Systran/faster-whisper-small) |
| `medium` | The default for multilingual transcription | [Whisper Medium](https://huggingface.co/Systran/faster-whisper-medium) |
| `large-v3` | Compare accuracy on difficult recordings when more memory and time are available | [Whisper Large v3](https://huggingface.co/Systran/faster-whisper-large-v3) |
| `large-v3-turbo` | Compare a faster large-model variant on your audio | [Whisper Large v3 Turbo](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo) |

Run `uv run --no-sync transcribe models list --available` for all built-in choices. Optional English alignment uses a separate model, and vocal detection for songs uses HT-Demucs. [Alignment setup](CLI_GUIDE.md#forced-alignment-and-subtitle-checks) · [Vocal detection setup](docs/WEB_GUIDE.md#detect-vocal-sections-in-songs)

Download a model while online, then use the same model on a local file. The second command uses cached dependencies and model weights on macOS or Linux.

```sh
uv run --no-sync transcribe models download small
HF_HUB_OFFLINE=1 uv run --offline --no-sync --no-python-downloads transcribe "recording.wav" --model small
```

In Windows PowerShell, run `$env:HF_HUB_OFFLINE = "1"` before the offline `uv run` command. In the web app, use **Manage models → Check and download model**, then choose **Use** next to the downloaded model. See [CLI model commands](CLI_GUIDE.md#manage-downloaded-models) and [offline web setup](docs/WEB_SETUP.md#launch-with-model-downloads-disabled).

## How it works

1. **Open the source.** Read a local file or retrieve remote media, select an audio track, and decode it while preserving playback offsets and gaps.
2. **Recognize the audio.** Run Whisper locally in bounded windows. For a selected clip, keep timestamps on the full recording's timeline. Word times are estimates.
3. **Validate and export.** Check the timestamps, write the requested formats with a shared run-specific filename stem, then publish a completion manifest with file checksums. TXT is for reading, JSON includes timings and provenance, SRT works with editors and players, and WebVTT works with browsers.

See [architecture](docs/ARCHITECTURE.md), [output naming](docs/OUTPUT_NAMING.md), [validation and tested limits](docs/VALIDATION.md), and [the local security boundary](docs/SECURITY.md).
