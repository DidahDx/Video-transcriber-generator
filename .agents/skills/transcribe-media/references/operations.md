# Additional operations

Use the same trusted PY executable and working directory as the main instructions. Replace placeholders with individual arguments.

## Model preparation

1. For built-in names use `PY -I -m transcriber models list --available --json`. For an explicitly chosen local model directory, verify it is trusted and use its absolute path without a revision.
2. Run `PY -I -m transcriber models check MODEL --json`. The hardware estimate is advisory. With permission to contact the Hub, add `--download-size` to check total and remaining bytes. For a requested revision include `--model-revision COMMIT` throughout. Use the same absolute `--model-dir` for all model and transcription commands if using a custom cache.
3. Explain the model, remaining download size if known and storage warnings. Obtain approval before downloading. Respect existing offline settings. If offline or declined, offer cached options and stop.
4. Once approved run `PY -I -m transcriber models download MODEL --json --progress json`. Pin the checked revision when available. Check exit status and the returned revision, then pass `--model MODEL --model-revision COMMIT` to the job. Do not remove cached models.
5. Optional English alignment and vocal separation need separate assets. If missing, follow the project CLI guide with permission. The skill cannot fetch those assets during inference.

## Saved results

- For integrity checks run `PY -I -m transcriber verify-exports --error-format json -- "/work/run.manifest"`. If specific formats are expected add `--formats json,srt` before `--` with the exact requested set. Require exit zero and verified true.
- For new formats use the authorized transcript JSON. Verify its companion manifest first when present. If it fails, stop. If absent, disclose that input integrity is unconfirmed and proceed only for a trusted user-supplied JSON.
- Run `PY -I -m transcriber reexport --formats srt,vtt --output-dir "/work/transcripts" --error-format json -- "/work/run.json"`. Require exit zero. Derive the new manifest by replacing the extension of a returned path with `.manifest`. Verify it against exactly the new formats before reporting paths. Never guess by file modification time.
