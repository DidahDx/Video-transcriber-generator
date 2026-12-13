# Video Transcript Generator

A local website and CLI for timestamped transcription of local audio/video files, `file://` URLs, YouTube/Twitch recordings and direct HTTP(S) media URLs. Speech recognition runs locally with faster-whisper. Local recognition requires no API key. Transcription runs on your device without per-minute charges or a cloud transcription service. Once the model weights are available, local files can be transcribed without internet access.

YouTube links transcribe the audio locally by default. Use `--youtube-captions` to retrieve an existing caption track, or `--no-vad` to transcribe singing with speech filtering disabled. The generation method is recorded in filenames and output metadata. See [YouTube transcription research and selection rules](docs/YOUTUBE_TRANSCRIPTS.md).

## Start the website

1. [Download and unzip the project](docs/WEB_SETUP.md#step-1--download-the-project).
2. [Set up the app](docs/WEB_SETUP.md#step-2--set-up-the-app). Follow the guided or manual instructions for macOS, Linux, or Windows. The guided setup asks before downloading files.
3. [Launch the website](docs/WEB_SETUP.md#step-3--launch-the-website).

When the launcher prints an address, open it in your browser. Choose a file or paste a link, select your export formats, and choose **Transcribe**. Keep the launcher window open while you use the site. Press **Ctrl+C** to stop it. The [web guide](docs/WEB_GUIDE.md) covers playback, advanced settings, and saved results.

## Start the CLI

Install Python 3 and [uv](https://docs.astral.sh/uv/getting-started/installation/) once. Then open a terminal in the project folder and pass an audio or video file or a URL to the launcher.

```bash
python3 start.py "/path/to/recording.mp3"
```

The launcher sets up Python 3.12 and installs the locked dependencies as needed. The first audio run downloads the free Whisper model from Hugging Face. Transcription runs locally and writes timestamped TXT, JSON, SRT, and WebVTT files to `transcripts/`. No private files or API keys are needed.

Run `python3 start.py --help` for options. For a public test recording, offline use, or setup without the launcher, see the [CLI guide](CLI_GUIDE.md#manual-setup).

Run `python3 start.py models --help` to list, check, download, or delete local models. The CLI and web app share the same model cache by default. [Model management commands](CLI_GUIDE.md#manage-downloaded-models)

For YouTube audio extraction, install Node.js or Deno. To retrieve YouTube's existing captions, use a separate invocation.

```bash
python3 start.py "https://www.youtube.com/watch?v=VIDEO_ID" --youtube-captions
```

Replace `VIDEO_ID` with your video's ID. See the [CLI guide](CLI_GUIDE.md) for troubleshooting.

Generated files are Git-ignored and named with a UTC run timestamp, source provider/ID and a unique run token. `--name` adds an optional label. Every run also writes a JSON completion manifest with file checksums, model provenance and a structured speech outcome. See [automating results](CLI_GUIDE.md#automate-results) and [output naming and retrieval](docs/OUTPUT_NAMING.md).

The CLI preserves silence and audio/video offsets. It transcribes long recordings in bounded windows and supports retrying a [playback time range](CLI_GUIDE.md#long-recordings-and-clip-ranges). It provides live or plain progress, JSON events for automation, recovery instructions on errors, configurable input limits and protected output publication. Use [forced alignment and subtitle checks](CLI_GUIDE.md#forced-alignment-and-subtitle-checks) to refine English word timings, align supplied lyrics, or review cue readability.

Project rules: [AGENTS.md](AGENTS.md). Research/planning: [RESEARCH.md](RESEARCH.md), [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md), [INPUTS.md](INPUTS.md). The CLI guide describes the current features.

See [validation results](docs/VALIDATION.md), [architecture](docs/ARCHITECTURE.md), [security boundary](docs/SECURITY.md) and [CLI feedback research](docs/CLI_FEEDBACK.md) for implementation details and tested limits.

The two user-supplied music/spoken reference cases are registered in [reference audio tests](docs/REFERENCE_AUDIO_TESTS.md). Read [free transcription engines by use case](docs/FREE_TRANSCRIPTION_ENGINES.md) before choosing an additional model or backend.
# Video-transcriber-generator
