# Use Transcribe Media with an AI assistant

Choose the assistant and chat model in your preferred host. Choose the recognition model separately, for example Whisper medium or small. The skill uses the same local transcription code and export checks as the CLI. It needs local command access. Local recognition needs no web server, MCP server or speech API key.

For [Gemini transcription](../CLI_GUIDE.md#use-gemini-transcribe-1), save a key yourself and explicitly request Gemini, the profile and a clip up to ten minutes. Open the temporary review link yourself on the same computer and approve any charges within five minutes. Use the CLI or website if your assistant cannot relay a private link while the job runs.

## Set up once

1. Complete [project setup](../README.md#setup). Open the downloaded project folder in your local assistant. Check the folder contains `.agents/skills/transcribe-media/SKILL.md`. Some file browsers hide dot folders.
2. Choose the appropriate location below. Restart the host or refresh its skill list after installation. Review the [skill instructions](../.agents/skills/transcribe-media/SKILL.md) before trusting the project.
3. Check the installed recognition models through **Manage models** in the [local web app](WEB_GUIDE.md) or run `uv run --no-sync transcribe models list --json` in the project. The default is medium. If no suitable weights are cached, the skill asks before downloading. You can also [prepare models manually](../CLI_GUIDE.md).
4. Try a local file you have permission to process. In Codex, select `$transcribe-media` or use the prompt below. For another workspace, give the assistant the trusted transcriber project location and the absolute media path. Keep the installed project available.

| Local host | Where to put the skill |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | Already in the project. Select it from the skills menu. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/), [OpenCode](https://opencode.ai/docs/skills/) and [compatible GitHub Copilot clients](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | Use the included `.agents/skills/transcribe-media/` directory in a version with project skills enabled. |
| [Claude Code](https://code.claude.com/docs/en/skills) | Copy the whole `transcribe-media` directory into `.claude/skills/` in the intended project. Invoke `/transcribe-media`. |

For another project, copy the complete folder to its matching discovery location. Keep one active copy per host and update copied files alongside the Python package. The skill folder alone contains instructions, not the recognition engine. A remote chat without access to your local files and Python environment cannot run this workflow.

## Check local provider status

The skill may check a named profile on request using `.venv/bin/python -I -m transcriber.agent providers status gemini --profile default --json` (Windows uses `.venv\Scripts\python.exe`). It reports only provider and saved status. The agent entry point rejects connect, replace and remove. Use the [private CLI prompt](../CLI_GUIDE.md#manage-provider-keys) yourself for those actions. Saving credentials does not enable online recognition.

## Example requests

> Use $transcribe-media to transcribe imports/interview.wav with medium. Save JSON and SRT. Keep the transcript out of chat.

> Use song mode for my recording. Use the cached small model and make WebVTT subtitles. Stay offline.

> Verify this saved manifest, then use the matching transcript JSON to create a text file without running recognition again.

A successful job returns verified paths, generation method, language, model provenance when available, speech outcome and warnings. A silent recording can produce valid files with no words. Verification checks file integrity. Review recognition and timing against the recording when accuracy matters.

## Check the local integration

From the trusted project root on macOS or Linux, run the following with an existing recording and cached model. In PowerShell replace `.venv/bin/python` with `.venv\Scripts\python.exe`.

```sh
.venv/bin/python -I -m transcriber.agent --help
.venv/bin/python -I -m transcriber.agent --formats json,srt --output-dir transcripts -- "imports/interview.wav"
```

The runner reads cached weights only. For a public link, explicitly authorize retrieval and add `--online-source` before `--`. Model downloads are a separate operation. With a custom cache, use the same `--model-dir` for inventory, downloads and transcription. If a cached revision has no default reference, supply its full `--model-revision` from the inventory.

The runner prints one JSON receipt to stdout after checking all requested files against the manifest. Use `--progress json` for events on stderr. Check the exit status first. Argument errors can be plain text. When verification fails, keep the original bundle intact and investigate before retrying.

## Privacy and model choice

The skill uses the assistant you already selected. For a local chat model, [OpenCode with Ollama](https://docs.ollama.com/integrations/opencode) is one possible setup. Pick a model with reliable tool calling. The local recognition model must be compatible with faster-whisper.

Hosted assistants can receive prompts, filenames, tool output and any text they inspect, and may charge for usage. For sensitive recordings use a trusted local host and model, restrict file access, disable remote integrations, cache weights first and block network access. The runner's online-source check and Hub offline setting do not sandbox the assistant or other commands.

## Validation

Run `.venv/bin/python -m pytest -q tests/agent` after setup with development dependencies. For each host, check explicit invocation and a natural request with a disposable recording. Confirm the assistant asks before an uncached download, respects refusal, verifies the exact formats and leaves transcript text out of an export-only response. A request to summarize an existing paragraph should not trigger media processing.

The included skill was discovered by Codex locally. The other host paths follow their published documentation and still need end-to-end testing with the chosen assistant model.
