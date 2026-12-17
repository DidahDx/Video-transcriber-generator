# Use the transcription CLI

## Start with the launcher

With Python 3 and [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run this from the project folder.

```bash
python3 start.py "recording.mp3"
```

The launcher installs the locked dependencies and uses Python 3.12. It accepts the same inputs and options as `transcribe`. Run `python3 start.py --help` to list them without setting up the environment. The examples below use the activated shell from [manual setup](#manual-setup).

## Run from an AI assistant

The [Transcribe Media skill](docs/AGENT_SKILL.md) uses the same audio pipeline. Run `.venv/bin/python -I -m transcriber.agent --help` to inspect the agent command. It requires cached models, explicit authorization for online sources and verified exports. The regular CLI retains its existing defaults.

## Manage provider keys

This optional feature saves keys in your operating system's credential store. It never signs in to a provider, checks your balance or sends audio. Local transcription needs no key. Only Gemini currently supports transcription with a saved key. Run the following from the project folder after [setup](README.md#setup).

```sh
uv run --no-sync transcribe providers connect gemini
uv run --no-sync transcribe providers status gemini
```

Enter the key only at the hidden prompt in your own terminal. It will not appear as you type. Use `gemini`, `groq`, `openai` or `elevenlabs`. The default profile is `default`. For separate profiles add the same option to each command, for example `--profile work`. Profile names are visible metadata. Use 1–32 lowercase letters, digits, underscores or hyphens, starting with a letter or digit.

```sh
uv run --no-sync transcribe providers status gemini --profile work --json
uv run --no-sync transcribe providers replace gemini
uv run --no-sync transcribe providers remove gemini
```

Connect refuses to overwrite a saved entry. Replace and remove require confirmation. Saving checks that the stored value matches what you entered. Status reports presence only. Removing a local key does **not** revoke it at the provider. Revoke obsolete keys in your provider account.

If you see `PRIVATE_INPUT_REQUIRED`, use a private interactive terminal without redirects. For `VAULT_UNAVAILABLE`, unlock the native credential store, check the profile status and review [platform requirements](docs/SECURITY.md#api-key-protection). Never pass a key as a command argument or put it into a script, profile name, URL, browser field or chat.

## Use Gemini Transcribe 1

[Save a Gemini key](#manage-provider-keys) first. Choose the default profile or add `--profile work` for a named profile. Keep the key out of the command.

```sh
uv run --no-sync transcribe "recording.wav" --provider gemini --start-seconds 0 --end-seconds 60
```

1. The app prepares the recording locally. Select up to 10 minutes per request. Digital silence skips the upload.
2. Review the source, profile, time range, WAV size and estimated cost. Type `SEND` to approve one upload or press Enter to cancel. With redirected input or stderr, or `--progress json`, open the private local review URL from the stderr approval event within five minutes.
3. Check the exports marked `gemini-asr`. Word times use the original timeline. JSON schema 1.6 records the upload and cost estimate. For song settings, supplied lyrics, alignment and Whisper tuning, use local recognition.

Google [estimates about US$0.0032 per minute](https://ai.google.dev/gemini-api/docs/models/gemini-transcribe-1), or US$0.032 for ten minutes. Free quota may apply. The estimate is not a spending limit or balance check. Actual usage may differ. Never submit sensitive material. [Google’s terms](https://ai.google.dev/gemini-api/terms) allow product improvement and human review for unpaid services in some regions. Stopping after sending cannot recall audio or reverse charges. Check usage before retrying. Each retry requires new approval.

## Generate a transcript

By default, speech recognition runs on your device with no subscription, per-minute charge, or API key. The first model download and online sources need internet access. The app checks the cache first, so later runs on local files with the same cached model work without a connection. Set `HF_HUB_OFFLINE=1` to explicitly prevent Hugging Face downloads.

Local audio:

```bash
transcribe "/path/to/recording.mp3"
```

Local video:

```bash
transcribe "/path/to/video.mp4"
```

Local file URL (encode spaces as `%20`):

```bash
transcribe "file:///path/to/my%20recording.wav"
```

Replace `VIDEO_ID` in these commands with the ID from your YouTube link.

```bash
transcribe "https://www.youtube.com/watch?v=VIDEO_ID" --language en
```

Retrieve an existing YouTube caption track with a separate command.

```bash
transcribe "https://www.youtube.com/watch?v=VIDEO_ID" --youtube-captions
```

If captions are unavailable, the command exits with `YOUTUBE_CAPTIONS_UNAVAILABLE`. Omit `--youtube-captions` to run local audio recognition. Existing scripts may still pass `--audio-only` to request the default audio mode explicitly.

For singing, use `--song` to keep audio outside detected speech and give Whisper the preceding text as context within each inference window. If that produces repeated or invented phrases, try `--no-vad` on its own to keep the audio without carrying the previous text. [YouTube selection and research](docs/YOUTUBE_TRANSCRIPTS.md)

### Social video links

Paste the full public post link in quotes. No platform flag is needed. For example, replace the placeholder with a Reel you have permission to transcribe.

```sh
python3 start.py "https://www.instagram.com/reel/REEL_ID/"
```

| Platform | Link to copy |
| --- | --- |
| Facebook | A Reel, Watch video, page video or video post |
| Instagram | A Reel or single video post |
| Reddit | A post with a Reddit-hosted video, preferably its comments page |
| X / Twitter | A status with video on x.com or twitter.com |
| LinkedIn | A public video post or activity URL |
| Snapchat | A public Spotlight video |
| Pinterest | A video Pin on pinterest.com or pinterest.co.uk |
| Douyin | A public video URL containing `/video/` |
| Weibo | A video post, mobile status or TV show page |
| Bilibili | A video page with a BV or av ID. Keep `p` to select a part |

These sources use the same timestamp and export options as local recordings. Select one completed video with audio. Profiles, albums, live streams and posts linking to unrelated sites are outside this workflow. [yt-dlp support](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md) depends on public access. A login, region restriction or verification challenge can prevent retrieval. The app does not read browser cookies. If access fails, try an authorized local file.

The app removes fragments and unrecognized query fields, including `utm_*`, `fbclid`, `igsh` and referral tags, before requesting a platform video. It keeps necessary selectors such as a Facebook Watch ID or Bilibili part. Supported short links include `fb.watch`, `redd.it`, `pin.it`, `v.douyin.com` and `b23.tv`. Redirects must lead to a supported page on the same service. Prefer the full URL to avoid sending a unique share code. Cleanup cannot hide your IP address or prevent server-side analytics. A pasted URL can remain in your shell history.

### TikTok and link cleanup

```bash
python3 start.py "https://www.tiktok.com/@USERNAME/video/VIDEO_ID"
```

Paste a public video URL or a TikTok share link from `vm.tiktok.com`, `vt.tiktok.com` or `www.tiktok.com/t/`. Use the full video URL if a share link expires or redirects to the home page. Profiles, feeds and live streams are unsupported. Add `--song` for music.

The CLI automatically removes query parameters and fragments from TikTok video links. YouTube and Twitch keep video selection and timing parameters. Short links require sending the share code to TikTok to resolve the video. Prefer a full video URL to skip that request. Direct media links on other hosts retain their query parameters because downloads can depend on a signature.

Twitch completed recording:

```bash
transcribe "https://www.twitch.tv/videos/VIDEO_ID"
```

See [the Twitch smoke test](docs/VALIDATION.md#twitch-vod-end-to-end-validation) for a verified public highlight and the repeatable download-to-export test.

Direct online audio/video file:

```bash
transcribe "https://example.com/recording.mp3"
```

Replace example paths, hosts and `VIDEO_ID` with your media. Keep paths and URLs in quotes. No API key is needed. The model runs locally; first use downloads its weights to `.cache/models/`.

## Find the output

The CLI prints the generated paths. By default, files go into `transcripts/`:

| File | Contents |
| --- | --- |
| `NAME.txt` | Readable transcript with segment start/end timestamps |
| `NAME.json` | Word and segment timings, language, engine details and warnings |
| `NAME.srt` | Subtitles for editors/players |
| `NAME.vtt` | WebVTT subtitles |

`NAME` includes `transcript_`, the UTC run timestamp, source type, source ID/local filename, generation method, and a short unique run token. All four formats share it. Example: `transcript_20261212T140506Z_youtube_VIDEO_ID_audio-asr_r0123456789ab.json`. Methods are `youtube-captions`, `youtube-auto-captions`, `audio-asr` and `text-aligned`. See [filename and retrieval rules](docs/OUTPUT_NAMING.md).

Transcript timestamps keep the original media timeline, including silence. Caption runs preserve provider cue timing without fabricating word timestamps. Audio-ASR word times are estimates. English audio can use optional forced alignment. JSON records provenance, TXT shows a generation header, VTT includes a NOTE, and SRT identifies the method in its filename. Generated output folders and transcript files are Git-ignored.

## Useful options

```bash
# Choose output directory and an optional filename label
transcribe "recording.mp4" --output-dir results --name interview

# Choose language and model; omit --language for automatic detection
transcribe "recording.wav" --language en --model small --compute-type int8

# Generate only text and subtitles
transcribe "recording.wav" --formats txt,srt

# Each rerun gets a new timestamp/run token and keeps earlier results
transcribe "recording.wav" --name interview

# Choose the second audio track (indexes start at 0)
transcribe "video.mkv" --audio-stream 1
```

The default model is multilingual Whisper `medium` on CPU. Choose `small` or `tiny` for a lighter run, or `large-v3` when more time and memory are available. Accuracy depends on the recording.

For low-frequency noise such as mic rumble or electrical hum, try `--reduce-rumble`. It applies an 80 Hz high-pass to the audio used for recognition and alignment. The original media and playback timeline remain intact. JSON records the filter and its signal statistics. The option is off by default and applies to audio jobs.

```bash
python3 start.py "recording.wav" --reduce-rumble
```

### Repeated lyrics and local spellings

Song mode checks both sides of a window boundary for a lyric that both windows would otherwise discard. It keeps one observed word when the text matches and the timings overlap by at least half the longer duration. Separate repetitions keep their timestamps.

Use `--hotwords` to suggest short names or phrases throughout automatic recognition. Use `--initial-prompt` for opening context. Hints can bias the result, so check unfamiliar spellings against the audio.

```bash
python3 start.py "song.wav" --song --hotwords "Kisumu, Nakuru"
python3 start.py "song.wav" --song --song-silence-guard
```

If the model invents lyrics during a break, try `--song-silence-guard`. This optional Whisper setting checks suspicious words near pauses with a two-second silence threshold. It may skip quiet singing. Leave it off when checking for missed lyrics. The JSON engine fields `hotwords_enabled` and `hallucination_silence_threshold_seconds` record the settings. Both options require automatic audio recognition.

### Detect vocal sections in a song

Download the optional 166 MB HT-Demucs checkpoint and save it as `htdemucs_fp16weights.onnx` in `.cache/models/`. A copy in the folder passed to `--model-dir` takes priority over the default. This step is separate from downloading the Whisper model. The app checks the separator file's checksum and uses it locally. [Download the pinned vocal separator](https://huggingface.co/StemSplitio/htdemucs-onnx/resolve/d54ed9eb60e258ea82131c6ee14578628816456a/htdemucs_fp16weights.onnx?download=true)

```bash
python3 start.py "song.wav" --song --detect-vocals
```

The optional CPU scan is for tracks up to 15 minutes. It estimates where vocals occur and transcribes the original mix around those sections. JSON records the checkpoint revision and likely instrumental intervals under `engine.vocal_detection`. If no clear vocals are detected or the guided pass produces no lyrics, recognition retries in standard Song mode and reports the fallback. Use `--song` alone to compare against the full track. Supplied-text alignment uses its separate `--align-text` mode.

### Manage downloaded models

The CLI and web app use the same cache, `.cache/models/` by default. Use `--model-dir PATH` on a command to select a different cache.

```bash
python3 start.py models list
python3 start.py models list --available
python3 start.py models check large-v3-turbo --download-size
python3 start.py models download large-v3-turbo
UV_OFFLINE=1 HF_HUB_OFFLINE=1 python3 start.py "recording.wav" --model large-v3-turbo
python3 start.py models delete large-v3-turbo
```

`check` reads local free space, memory when available, and CUDA availability with `--device cuda`. Hardware estimates are advisory. Pass `--download-size` to see the model size and the files still to fetch without downloading model weights. Downloads check the Hub's file sizes against free disk space and show bytes and transfer speed on stderr. Use `--model-revision COMMIT` on download and transcription to select the same exact Hub commit.

Run `python3 start.py models list --json` to see each model’s complete cached commits in `revisions`. The first entry, also returned as `revision`, is the most recently modified complete snapshot. Partial downloads are excluded. For offline reuse, copy the full hash you want and pass `--model-revision COMMIT` with the same model and cache folder. This works even when the cache has no default branch reference.

`list --available` shows the built-in model names you can download. All four commands support `--json` for results. `download` also supports `--progress json` for progress events on stderr. `delete` asks for confirmation in an interactive terminal. Pass `--yes` to confirm from a script. Delete removes the named Hub model's revisions from the selected cache. Run it after jobs using that model have finished.

The web **Song** option corresponds to `--song`. For playback and subtitle review outside the browser, use the CLI's timestamped SRT or WebVTT export in a compatible media player.

### Find the matching web controls

Core changes are available through both interfaces. For the same source and settings, they use the same local processing rules, model revisions, timestamps, and export formats.

| CLI option or command | Matching web control |
| --- | --- |
| `--model`, `--model-revision`, and `models list/check/download/delete` | **Settings → Language and model** and **Manage models** |
| `--song` | **Song** |
| `--no-vad` | **Keep audio outside detected speech** under **Audio and timing** for speech |
| `--reduce-rumble` | **Reduce rumble** under **Audio and timing** |
| `--youtube-captions` | **Use existing captions** for a YouTube link |
| `--align` | **Refine English word timings** under **Audio and timing** |
| `--align-text` and `--alignment-anchors` | **Align lyrics I already have**, with reference and optional anchors in **Audio and timing** |
| `--formats`, `verify-exports`, and `reexport` | **Export files** and **Verify and re-export** |

The browser has its own local path and session restrictions. See [the web interface guide](docs/WEB_GUIDE.md#equivalent-cli-options).

## Forced alignment and subtitle checks

Use `--align` to refine Whisper's English word timestamps. Use `--align-text` when you already have the English lyrics or transcript, with one cue per nonempty UTF-8 line.

Supplied lyrics keep their original wording, including small numbers. The aligner expands simple numbers for acoustic matching and keeps lines untimed when the evidence is weak.

```bash
python3 start.py "recording.mp4" --align --language en
python3 start.py "song.wav" --align-text "imports/lyrics.txt"
```

These modes use a separate English alignment model. The first use downloads about 116 MiB of weights. Set `HF_HUB_OFFLINE=1` after caching to run against local files offline. Supplied-text alignment skips speech recognition and uses a five-minute audio limit per invocation. Match the text to the chosen range if you use `--start-seconds` and `--end-seconds`.

Refinement preserves the spoken transcript and keeps Whisper timings for segments with weak alignment. Supplied text is preserved in TXT and JSON. Uncertain lines are marked `[untimed]` in TXT and appear with null times in JSON. SRT and WebVTT contain timed lines only. Review lyrics over music and language switches by listening to the source.

The JSON field `subtitle_quality` reports readability issues by cue number, including reading speed above 20 characters per second, more than two lines, lines longer than 42 characters, and display time below 0.8 seconds. A warning points to the report when cues are flagged. These checks do not retime the exports. See [alignment validation](docs/VALIDATION.md#local-forced-alignment-and-subtitle-checks).

### Songs and mixed-language speech

Use `--alignment-anchors` with `--align-text` to guide a known-text alignment. Each entry in the JSON array gives the one-based nonblank lyric line and its approximate position in original playback seconds. With start-only anchors the local aligner searches between consecutive anchors, and it can leave lines untimed.

```json
[{"line": 1, "start_seconds": 5.0}, {"line": 7, "start_seconds": 27.5}]
```

For manually reviewed subtitle timing, supply `end_seconds` for every listed line. This writes those exact ranges as cues, leaves unlisted lines in the transcript without timing, and skips acoustic model inference. Use increasing, nonoverlapping ranges in either mode. Save private lyric and anchor inputs under the ignored `imports/` folder.

```bash
python3 start.py "song.wav" --align-text imports/lyrics.txt --alignment-anchors imports/anchors.json
python3 start.py "conversation.wav" --mixed-language
```

`--mixed-language` enables experimental language redetection during local recognition. Use it on audio with language switches and compare with the default on your recordings. A single output language remains the primary detected language, and individual word language labels are unavailable.

## Long recordings and clip ranges

Recognition uses one model and processes at most 120 seconds of audio per core window, with up to two extra seconds of context on each side. Lower `--window-seconds` within the 10–120 second range if you need smaller inference buffers.

```bash
python3 start.py "recording.mp4" --window-seconds 60
python3 start.py "recording.mp4" --start-seconds 120 --end-seconds 180
```

Clip ranges use the original playback clock. A clip beginning at 120 seconds still has timestamps near 120 seconds in every export. Either end can be omitted. The CLI still reads and prepares the source in full. A range limits recognition work. When available, JSON records the actual range and the number of inference windows. If adjacent windows share VAD context, the exact total duration retained after filtering may be unavailable.

For explicit clip ranges, JSON includes `audio.selected_signal` with levels and silence for the selected samples. The top-level audio measurements retain their whole-track scope. Selected-range low-level duration is measured using one-second blocks and can include a shorter final block.

## Progress and stopping

The CLI shows stages, elapsed time and measurable progress. Interactive terminals get a live display; redirected output gets plain lines. Unknown work, such as model loading, does not get a guessed percentage.

Media downloads also show downloaded/total size and measured transfer speed, for example:

```text
Downloading platform audio… 45% | 12.0 MiB / 26.5 MiB | 3.2 MiB/s
Downloaded platform audio 100% | 26.5 MiB / 26.5 MiB | 6.7 MiB/s
```

Estimated totals have a `~` prefix. Unknown totals show the amount downloaded. The final transfer size stays visible after the terminal moves to the next stage. JSON records `completed`, `total`, `unit: "bytes"`, `rate_per_second`, and `total_is_estimate`, with a `downloaded` event at completion. Transfer speed and estimated time remaining appear when measurements are available.

```bash
transcribe "recording.mp4" --progress plain
transcribe "recording.mp4" --quiet
transcribe "recording.mp4" --progress json --error-format json
```

Progress/errors go to stderr; stdout contains output paths. JSON progress is one event per line. Application failures support JSON errors; argument-parsing errors remain plain text.

Press **Ctrl+C** to cancel. Temporary media is removed; existing outputs stay in place. This version does not resume interrupted inference.

## Automate results

Run the CLI, check its exit status and take any output path from stdout. Replace that path's extension with `.manifest` to find the run's JSON completion manifest. A JSON transcript also names it in `run.manifest_filename`. This works when exporting only TXT, SRT or VTT.

The CLI publishes the manifest after every requested format has been written. Treat a missing manifest as an unconfirmed run. For a verified bundle, require `complete: true`, compare the format list to the formats you requested, and check each listed file's size and SHA-256. All listed filenames are relative to the manifest directory. A partial publication can leave some exports behind. The transcript JSON's existing `complete` field describes the document itself.

`speech_outcome` appears in the manifest and transcript JSON. A successful run with no recognized speech still exits with status zero and exports the requested files.

| Status | Meaning |
| --- | --- |
| `recognized` | Audio recognition returned at least one segment. |
| `no_speech` | Audio recognition returned no segments. The reason is `digital_silence`, `vad_removed_all`, or `no_recognized_segments`. |
| `not_applicable` | The run retrieved captions or aligned supplied text. |

The manifest records the Whisper repository and full resolved commit in `model_provenance`. Local Whisper directories have per-file SHA-256 values and a combined fingerprint. The run also records the tokenizer fingerprint, the bundled VAD asset hash when used, and the forced-alignment checkpoint when loaded. Digitally silent input can skip loading Whisper, in which case its provenance is null. [Hugging Face cache revisions](https://huggingface.co/docs/hub/en/local-cache)

Pass the exact commit reported by a previous run to reuse it. For example, this runs with a cached revision of `small`.

```bash
HF_HUB_OFFLINE=1 python3 start.py "recording.wav" --model small \
  --model-revision 536b0662742c02347bc0e980a01041f333bce120 --formats json,srt
```

### Verify or render saved transcripts offline

```bash
python3 start.py verify-exports "transcripts/run.manifest" --formats txt,json,srt,vtt
python3 start.py reexport "transcripts/run.json" --formats srt,vtt
```

Verification prints JSON on success and returns a nonzero exit code for missing or changed files. Pass `--formats` when you require a particular complete set. Re-export supports transcript schemas 1.3 through 1.6 and records the original run ID in the new bundle. It does not load media or models. Refer to the [transcript JSON Schema](docs/schemas/transcript-1.6.schema.json) and [manifest JSON Schema](docs/schemas/export-manifest-1.0.schema.json). Use the verification command for checksum and filename checks across files.

## Common fixes

| Error | What to do |
| --- | --- |
| `FILE_NOT_FOUND` | Check the path and quote spaces. |
| `URL_ESCAPED` | Copy the URL from the browser and quote it in the shell. Leave characters such as `?` and `=` unescaped inside the quotes. |
| `DNS_FAILED` | Check internet/DNS access. If running in an agent sandbox, allow network access and retry. |
| `YOUTUBE_CAPTIONS_UNAVAILABLE` | Check available subtitle languages and video access, or omit `--youtube-captions` for local recognition. |
| `JAVASCRIPT_UNAVAILABLE` | Install supported Node.js/Deno on PATH and run `uv sync --locked`. |
| `LOGIN_REQUIRED` / `ACCESS_DENIED` | Check access in a browser or provide an authorized local copy. |
| `RATE_LIMITED` / `NETWORK_TIMEOUT` | Check connectivity and wait before retrying. |
| `EXTRACTION_FAILED` | An unclassified extraction failure occurred; check connection/video access and report the code if it persists. |
| `MODEL_FAILED` | Check the model name and download connection; try `--model tiny --device cpu --compute-type int8`. |
| `OUTPUT_BUSY` | Wait for the export with that stem or retry to generate a new run token. |
| `OUTPUT_EXISTS` | Retry for a new run token, or choose another directory. `--overwrite` explicitly permits replacing a colliding output. |
| `NO_AUDIO` / `TRACK_MISSING` | Choose media with sound or another audio-track index. |
| `NETWORK_BLOCKED` | Use a public URL; for your own trusted local server, add `--allow-private-network`. |
| `AUDIO_RANGE_INVALID` | Choose start and end times within the source duration. |
| No speech detected | Check the audio track and try specifying `--language`. |
| The speech filter retained no audio | For singing, retry with `--song`. For speech over music, try `--no-vad`. |

For extensionless direct media URLs, add `--direct-url`. Defaults limit inputs to 2 GiB and four hours; adjust with `--max-download-mb` and `--max-duration` (seconds). Shorter inference windows can reduce memory pressure. The prepared audio and generated text still scale with recording length. Use `--download-timeout` to set the direct-download deadline; platform extraction has per-request timeouts and bounded retries.

All platform recordings depend on public access. Playlists and active livestreams are not supported. Local inference can run offline after weights are cached.

## Manual setup

For the direct `transcribe` commands, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these from the project folder. The activation command is for macOS and Linux.

```bash
uv sync --locked --python 3.12
source .venv/bin/activate
transcribe --version
transcribe "/path/to/recording.mp3"
```

You can also run `uv run --locked transcribe "/path/to/recording.mp3"` without activating the environment.

### Try the public sample

```bash
mkdir -p imports
curl -fsSL https://raw.githubusercontent.com/ggml-org/whisper.cpp/master/samples/jfk.wav -o imports/sample.wav
uv run --locked transcribe imports/sample.wav --language en
```

The first audio run downloads the default Whisper `medium` weights into `.cache/models/` if the model is missing. The environment, model cache, and generated outputs are created as needed. Git ignores these folders, imported media, credentials, and private reference fixtures.

### Run offline after the first transcription

Use the same model from the same directory. Set both variables on macOS or Linux to use the cached environment and model weights.

```bash
UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked transcribe imports/sample.wav --language en
```

Python 3.12+ is required. YouTube's full audio-extraction path also needs [Node.js](https://nodejs.org/en/download) or [Deno](https://docs.deno.com/runtime/getting_started/installation/) on PATH for local transcription of YouTube audio. Local files, direct media URLs, Twitch and TikTok do not require YouTube's JavaScript runtime.

PyAV wheels include FFmpeg libraries for decoding. Some platform extraction formats may additionally need a system FFmpeg executable; a playable local copy is the fallback.

## Run checks

With the environment activated, install the dev dependencies and run the checks.

```bash
uv sync --locked --python 3.12 --extra dev
ruff check start.py conftest.py src tests
ruff format --check start.py conftest.py src tests
HF_HUB_OFFLINE=1 python -X dev -m pytest -q -ra --strict-config --strict-markers \
  -W error::ResourceWarning -W error::pytest.PytestUnraisableExceptionWarning
```

See [quality checks](docs/QUALITY_CHECKS.md) to run the same checks in CI, measure transcription performance, or investigate memory retention.

The HTTP integration test opens a loopback server. In restricted environments, use `pytest -q -m "not integration"`, then run `pytest -q -m integration` with socket permission. Generated-media tests do not replace actual speech-inference validation.

Both supplied music/speech samples now have opt-in actual audio tests and reference-quality gates. See [reference-test commands](docs/REFERENCE_AUDIO_TESTS.md) and [free-engine recommendations](docs/FREE_TRANSCRIPTION_ENGINES.md).
