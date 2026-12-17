# Use the browser interface

Use the [beginner setup guide](WEB_SETUP.md) to install and launch the site on macOS, Linux, or Windows. Open the printed address in your browser. Press **Ctrl+C** in the launcher window to stop the service.

The manual launch command in that guide also accepts options such as `--port 8766`. Add options at the end of the command. If you already have Python and uv on your PATH, you can also launch with `python3 start_web.py` on macOS/Linux or `py start_web.py` on Windows.

The [Transcribe Media skill](AGENT_SKILL.md) can reuse models downloaded through **Manage models**. Use the same project and cache folder. The assistant runs independently of the browser.

## Check provider keys

Open **Settings → Provider keys**, select a provider and enter the non-secret profile name, then choose **Check saved status**. The website displays a setup command for that profile. Run it in a private terminal from the project folder and type the key at the hidden prompt. Check again after setup. See [manage provider keys](../CLI_GUIDE.md#manage-provider-keys) for replacement and removal.

Only the local saved status is checked. The browser has no key entry or reveal control. The check does not contact a provider, change the current transcript or enable online recognition.

## Optional Gemini upload

Choose **Recognition service → Online · Gemini Transcribe 1**, enter the saved profile name and select up to ten minutes. Click **Transcribe**, then **Review cost and approve upload**. In the new tab, verify the source, time range, WAV size, profile and estimated paid cost. Check the permission box and choose **Send audio once** or select **Cancel**. Return to the original tab for results. The link expires in five minutes.

Free quota may apply. Charges can exceed the estimate. Avoid sensitive recordings and read the [cost and privacy guidance](../CLI_GUIDE.md#use-gemini-transcribe-1). To keep recognition on your computer choose **Local · Whisper**.

## Transcribe

- **File** accepts a local audio or video file. Choose the file or drop it on the upload box.
- **Link** accepts a recording from YouTube, Twitch, TikTok, Facebook, Instagram, Reddit, X (Twitter), LinkedIn, Snapchat, Pinterest, Douyin, Weibo and Bilibili. You can also use a direct HTTP(S) media URL. See [supported post types](../CLI_GUIDE.md#social-video-links). YouTube offers local audio recognition and existing captions as distinct source methods.
- **Local path** reads an existing file from `imports/` directly. To change that folder, use `python3 start_web.py --media-root "/path/to/media"`.
- Choose **Song** for singing or music videos. It turns off speech filtering and gives Whisper the preceding text as context within each inference window. If you have a lyric sheet, **Align lyrics I already have** preserves its wording. Lines the audio cannot support with confident timing stay untimed.
- Select one or more formats. Pick **SRT** alone if you only need video subtitles. The completion manifest accompanies every export set.
- Leave settings at the defaults or expand **Settings** to change model and language, audio and timing, exports, or limits and diagnostics. The model cache, export and temporary folders can each use a subfolder under their respective project directory.
- For mic rumble or electrical hum, enable **Settings → Audio and timing → Reduce rumble**. Recognition and alignment use filtered audio, while the waveform and playback use the original analyzed track on the same timeline. The preset is off by default.
- Under **Settings → Language and model → Recognition model**, choose a suggested Whisper model or enter a compatible Hugging Face model ID or approved local model cache path. Leave the field blank to use the default multilingual Whisper `medium` model.
- If the selected model needs weights, the first job downloads them automatically. In **Transcript preview**, you can follow the model data ready, the file size as it becomes available, the bytes transferred, and the measured transfer speed. Later jobs reuse cached model files.
- On the main **Transcribe** page, open **Manage models** below the **Transcribe** button. Under **Downloaded models**, choose **Delete** next to the model and confirm to remove its cached revisions. Choose **Use** to select a downloaded model. If the model list is empty, check **Model cache subfolder** under **Settings → Advanced settings**. A blank field uses the default cache.
- **Check this computer** reads free disk space, system memory where the operating system reports it, and CUDA availability if selected. The local server performs the check without an OS permission prompt or sending specs to a third party. Storage is checked again against Hub file sizes before a new download. Memory estimates are advisory because the runtime settings and recording affect actual usage.

The action bar shows the recognition model, audio type and language. Choose **Change model** to edit recognition settings. **Manage models** shows which model is active and whether it is downloaded. The download picker selects a model to fetch. Click **Use** to activate it.

On small screens, the preview moves above the input form when a job starts. The form returns after the job finishes or stops. If the controls fail to load, check the launcher and select **Try again**.

## Clean shared links

Choose **Link** and paste the video URL. **Clean link** appears when sharing parameters can be removed. Click it to see the cleaned address before submitting. **Transcribe** also cleans platform links automatically. YouTube and Twitch keep video selection and time parameters. Facebook keeps its Watch ID and Bilibili keeps the selected part. Direct media URLs on other hosts keep their signatures. Prefer full public posts because resolving a short link can disclose its unique code to the platform. If the platform requires a login, use an authorized local copy.

For TikTok, prefer the full video address containing `/@username/video/` and the video ID. Short links still send the share code to TikTok. If a short link leads to the home page, paste the full video address instead. Leave **Treat as a direct media download** unchecked for platform pages.

## Repeated lyrics and local spellings

Choose **Song** to keep repeated words when overlapping audio windows agree on a lyric at the boundary. The app uses the timing observed in the audio.

- In **Settings → Language and model → Recurring vocabulary**, enter a few names or regional spellings separated by commas. These hints apply throughout automatic recognition. Check the result against playback because hints can also introduce incorrect words.
- In **Settings → Audio and timing**, try **Reduce invented lyrics during pauses** if words appear during instrumental breaks. This optional Song setting uses a two-second silence threshold and can miss quiet vocals. Leave it off when investigating missing lines.

## Detect vocal sections in songs

1. Download the optional 166 MB HT-Demucs checkpoint and save it as `htdemucs_fp16weights.onnx` in `.cache/models/` inside the project folder. A copy in your selected model cache subfolder takes priority over the default. [Download the pinned vocal separator](https://huggingface.co/StemSplitio/htdemucs-onnx/resolve/d54ed9eb60e258ea82131c6ee14578628816456a/htdemucs_fp16weights.onnx?download=true)
2. Choose **Song**, then turn on **Settings → Audio and timing → Detect vocal sections**.
3. Start transcription. The CPU scan estimates when vocals occur and uses those timings to guide recognition on the original mix. The transcript and audio player use the original timestamps.

The scan works offline after the checkpoint and the selected speech model are available locally. Use it on tracks up to 15 minutes. It keeps uncertain passages and falls back to ordinary Song mode when it finds no clear vocals or the guided pass returns no lyrics. The original mix remains available in playback to check quiet vocals, backing vocals, or missed lines.

## Download once and transcribe offline

1. While connected, open **Manage models** below **Transcribe**. Under **Available models**, select **Model to download**, choose a model such as `small`, and click **Check and download model**. The list shows estimates where available. The app checks the actual model files and shows the size to fetch before asking you to confirm. For a custom model, choose it under **Settings → Language and model**. To pin a version, enter **Exact Hub revision** under **Advanced settings**. Return to **Manage models** and choose **Model from Settings** in the download list.
2. Once the model appears under **Downloaded models**, click **Use** next to it. You can then disconnect and transcribe a local file with that model. Keep the same cache folder. If several complete revisions are available, select the desired commit beside the model before clicking **Use**. By default, **Use** respects the exact revision in Settings for that model, then falls back to the most recently modified complete snapshot when the field is blank. Changing the recognition model clears the previous pin. The app checks its cache first, so the same server can keep running after you disconnect.

After setup, you can [explicitly disable online model checks](WEB_SETUP.md#launch-with-model-downloads-disabled). For a custom local model, keep its tokenizer with the converted weights. Remote media still needs a connection.

The same model cache is available from the [CLI model commands](../CLI_GUIDE.md#manage-downloaded-models).

## Equivalent CLI options

Core changes are available through both interfaces. Use the CLI for scripts and repeated runs with the same processing settings.

| Web control | CLI equivalent |
| --- | --- |
| **Recognition model** and **Manage models** | `--model`, `--model-revision`, and `python3 start.py models --help` |
| **Song** | `--song` |
| **Recurring vocabulary** | `--hotwords` |
| **Reduce invented lyrics during pauses** | `--song --song-silence-guard` |
| **Detect vocal sections** | `--song --detect-vocals` |
| **Reduce rumble** | `--reduce-rumble` |
| **Use existing captions** | `--youtube-captions` |
| **Refine English word timings** | `--align` |
| **Align lyrics I already have** | `--align-text` and optional `--alignment-anchors` |
| **Export files** and **Verify and re-export** | `--formats`, `verify-exports`, and `reexport` |

Transcript highlighting and audio playback are browser controls. The CLI provides the timed transcript as SRT or WebVTT for use in compatible media players. See [the matching CLI commands](../CLI_GUIDE.md#find-the-matching-web-controls).

## Follow and review a job

For a completed audio transcription, select **Play audio** in **Transcript preview**. The colored waveform fits the full analyzed audio into the player. Wider screens show more peak bars. The playhead and current transcript line follow playback. Click or drag on the waveform, or select a transcript timestamp, to jump to that point. With the waveform focused, the arrow keys move five seconds at a time. The audio uses the selected track and original timeline, including when you requested a time range. The local server retains up to 512 MiB of prepared audio per job in temporary storage until the job is removed or the server shuts down. Caption-only results use the platform's transcript and have no analyzed audio to play.

The selected file and current stage appear in **Transcript preview**. Once processing starts, you can visit **Guide** or **Verify and re-export** and return to **Transcribe** to see the current stage and elapsed time. Choose **Stop** in the preview to cancel the running job. If another tab is downloading a model when you submit, **Manage models** opens so you can follow or stop the download. If another transcription is running and this tab has no saved transcript, its progress opens in the preview.

The tab remembers a model download across navigation. If the connection drops, the app retries the status check up to three times. Access errors pause polling immediately. Choose **Reconnect to download** to check again or **Stop model download** to cancel. A failed replacement keeps the previous transcript available on reload until the new transcription starts.

Source and settings are locked while a transcription is preparing, running, or stopping. Wait for the file to finish uploading before navigating away. When the job completes, fails, or finishes cancelling, the input form becomes available again. The same browser tab restores the current transcription's result and playback position while the local server retains the job. Model downloads show progress under **Manage models**. The site asks for confirmation before replacing or clearing a completed transcript. Completed exports remain in `transcripts/` after the server closes.

Search the transcript using **Find in transcript**. Use **Previous** and **Next** to move between matching lines, and **Clear search** to return to playback tracking. Download the selected formats below the transcript. The waveform and playback remain available on reload while the completed job and its audio are retained by the local server.

## Verify and re-export files

Open **Verify and re-export** to select an export from your browser's Downloads or the project's `transcripts/` folder.

- For **Verify export bundle**, choose the `.manifest` and all matching exports together, then select **Verify files**.
- For **Re-export transcript**, choose the transcript `.json`, select the output formats you want, and select **Re-export**. Download the new files when the job finishes. The new exports reuse the timestamps from the JSON.

Each launcher session uses the server code that was loaded when it started. If an older session reports that it cannot open saved audio, keep that session open while recovering the result. Start a fresh launcher session for new jobs to use the current playback code.

## Local server boundary

The launcher binds to loopback, recognizes the printed host, and checks requests for the local browser session. Uploads go to temporary storage and are bounded by a 2 GiB browser upload ceiling and the selected lower input limit. One transcription worker runs at a time. Keep the service on the machine where you want transcription to run.

Trusted private-network direct URLs require both `python3 start_web.py --allow-private-network` and the per-job setting. Browser path selection is scoped to the approved media folder. For public hosting, see [the security boundary](SECURITY.md).
