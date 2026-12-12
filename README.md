# Video Transcript Generator

A working CLI for timestamped transcription of local audio/video files, `file://` URLs, YouTube/Twitch recordings and direct HTTP(S) media URLs. Speech recognition runs locally with faster-whisper. No API key or UI is required. Transcription runs on your device without per-minute charges or a cloud transcription service. Once the model weights are available, local files can be transcribed without internet access.

YouTube links now prefer available provider captions, with local audio fallback. Use `--audio-only` to opt out, or `--audio-only --no-vad` for the evaluated singing configuration. The generation method is recorded in filenames and output metadata. See [YouTube transcription research and selection rules](docs/YOUTUBE_TRANSCRIPTS.md).

## Quickstart from a fresh copy

Install Python 3 and [uv](https://docs.astral.sh/uv/getting-started/installation/) once. Then open a terminal in the project folder and pass an audio or video file or a URL to the launcher.

```bash
python3 start.py "/path/to/recording.mp3"
```

The launcher sets up Python 3.12 and installs the locked dependencies as needed. The first audio run downloads the free Whisper model from Hugging Face. Transcription runs locally and writes timestamped TXT, JSON, SRT, and WebVTT files to `transcripts/`. No private files or API keys are needed.

Run `python3 start.py --help` for options. For a public test recording, offline use, or setup without the launcher, see the [CLI guide](CLI_GUIDE.md#manual-setup).

For YouTube audio extraction, install Node.js or Deno. The CLI tries existing YouTube captions first. Add `--audio-only` to transcribe the audio locally. See the [CLI guide](CLI_GUIDE.md) for more commands and troubleshooting.

Generated files are Git-ignored and named with a UTC run timestamp, source provider/ID and a unique run token. `--name` adds an optional label. See [output naming and retrieval](docs/OUTPUT_NAMING.md).

The CLI preserves silence and audio/video offsets. It provides live or plain progress, JSON events for automation, recovery instructions on errors, configurable input limits and protected output publication. Native Whisper word timing is estimated; separate forced alignment and speaker diarization remain future work.

Project rules: [AGENTS.md](AGENTS.md). Research/planning: [RESEARCH.md](RESEARCH.md), [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md), [INPUTS.md](INPUTS.md). Those research documents describe a broader future application; the implemented scope is the CLI documented in the guide.

See [validation results](docs/VALIDATION.md), [architecture](docs/ARCHITECTURE.md), [security boundary](docs/SECURITY.md) and [CLI feedback research](docs/CLI_FEEDBACK.md) for implementation details and tested limits.

The two user-supplied music/spoken reference cases are registered in [reference audio tests](docs/REFERENCE_AUDIO_TESTS.md). Read [free transcription engines by use case](docs/FREE_TRANSCRIPTION_ENGINES.md) before choosing an additional model or backend.
# Video-transcriber-generator