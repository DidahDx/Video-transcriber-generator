# Video Transcript Generator

A working CLI for timestamped transcription of local audio/video files, `file://` URLs, YouTube/Twitch recordings and direct HTTP(S) media URLs. Speech recognition runs locally with faster-whisper. No API key or UI is required. Transcription runs on your device without per-minute charges or a cloud transcription service. Once the model weights are available, local files can be transcribed without internet access.

YouTube links now prefer available provider captions, with local audio fallback. Use `--audio-only` to opt out, or `--audio-only --no-vad` for the evaluated singing configuration. The generation method is recorded in filenames and output metadata. See [YouTube transcription research and selection rules](docs/YOUTUBE_TRANSCRIPTS.md).

## Quickstart from a fresh copy

Get the source folder and open a terminal in the directory containing `pyproject.toml` and `uv.lock`. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands. uv can install Python 3.12 and will create the local `.venv` from the lockfile.

```bash
uv sync --locked --python 3.12
uv run --locked transcribe --version
```

Use any local audio or video file that contains speech. Replace the example path with your own file.

```bash
uv run --locked transcribe "/path/to/recording.mp3"
```

Start with the public sample below if you don't have an audio file handy. Run it from the same project directory. The `imports/` folder is ignored by Git.

```bash
mkdir -p imports
curl -fsSL https://raw.githubusercontent.com/ggml-org/whisper.cpp/master/samples/jfk.wav -o imports/sample.wav
uv run --locked transcribe imports/sample.wav --language en
```

The first audio run downloads the default Whisper `small` model from Hugging Face to `.cache/models/`. The app runs recognition on your device without an API key or per-transcription charge. It creates `transcripts/` and prints paths to the timestamped TXT, JSON, SRT, and WebVTT files.

You only need the source and lockfile to start. The environment, model cache, and output folders are generated as needed. Private media, credentials, previous transcripts, and the ignored reference fixtures are unnecessary for normal use.

### Run offline after the first transcription

Use the same model from the same project directory. For macOS and Linux, set both environment variables to run without dependency or model downloads.

```bash
UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked transcribe imports/sample.wav --language en
```

For YouTube audio extraction, install Node.js or Deno. The CLI tries existing YouTube captions first. Add `--audio-only` to transcribe the audio locally. See the [CLI guide](CLI_GUIDE.md) for more commands and troubleshooting.

Generated files are Git-ignored and named with a UTC run timestamp, source provider/ID and a unique run token. `--name` adds an optional label. See [output naming and retrieval](docs/OUTPUT_NAMING.md).

The CLI preserves silence and audio/video offsets. It provides live or plain progress, JSON events for automation, recovery instructions on errors, configurable input limits and protected output publication. Native Whisper word timing is estimated; separate forced alignment and speaker diarization remain future work.

Project rules: [AGENTS.md](AGENTS.md). Research/planning: [RESEARCH.md](RESEARCH.md), [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md), [INPUTS.md](INPUTS.md). Those research documents describe a broader future application; the implemented scope is the CLI documented in the guide.

See [validation results](docs/VALIDATION.md), [architecture](docs/ARCHITECTURE.md), [security boundary](docs/SECURITY.md) and [CLI feedback research](docs/CLI_FEEDBACK.md) for implementation details and tested limits.

The two user-supplied music/spoken reference cases are registered in [reference audio tests](docs/REFERENCE_AUDIO_TESTS.md). Read [free transcription engines by use case](docs/FREE_TRANSCRIPTION_ENGINES.md) before choosing an additional model or backend.
# Video-transcriber-generator
# Video-transcriber-generator
