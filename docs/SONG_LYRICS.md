# Improving transcripts for Wrong Places

The supplied lyric sheet is the wording reference for this case. It has 53 lines and no timestamps. Keep the repeated lines in their original order. The older timestamped reference remains available for reproducing the original audio benchmark.

## What changed when we scored the corrected words

| Candidate | Word error rate against the supplied lyrics |
| --- | ---: |
| YouTube automatic captions | 26.1% |
| Local Whisper small with speech filtering off | 33.3% |
| Local Whisper small with filtering off and a short vocabulary prompt | 28.1% |

Scores compare the full output against 303 normalized reference tokens. They ignore punctuation, case and bracketed sound annotations. The lyric sheet starts at the first verse, so extra vocalizations or intro words count as insertions. These are sample-specific text scores. The sheet has no verified times for measuring alignment error. The prompt used hints from the supplied lyrics and therefore measures assisted recognition.

## Best route when the lyrics are available

Align the supplied lyrics to the audio and preserve the spelling verbatim. In forced alignment, the model listens for the timing of known words or lines. For this song, start with line-level cues. Use distinctive phrases to locate each verse and chorus, then verify repeated lines in playback order. Keep lines with weak acoustic evidence untimed for review, especially the language switch and any layered vocals. Record that the words came from the user and the timing came from alignment. [ISMIR guide to singing voice transcription and alignment](https://ismir2024program.ismir.net/tutorial_6.html)

An English speech aligner may struggle on sung phrases and the language switch. Qwen's recognition model lists singing and songs with accompaniment, while its separate forced aligner lists speech and 11 supported languages. Treat them as separate candidates. [Qwen3-ASR and ForcedAligner](https://github.com/QwenLM/Qwen3-ASR)

## When the lyrics are unknown

Compare a singing-capable recognizer on the original mix and a vocal stem. Score both against the same reference and listen to differences near ad-libs and the language switch. Research reports different results from vocal isolation across setups, so choose it based on this song's scores and playback checks. A short vocabulary prompt improved our local run but still left substantial errors. [Source separation study](https://arxiv.org/abs/2506.15514) · [JamendoLyrics evaluation](https://zenodo.org/record/14877443/files/000083.pdf)

The current CLI can run the vocabulary experiment through `--audio-only --no-vad --initial-prompt`. The CLI now supports `--align-text` for supplied English lyrics. In the full-mix offline trial it timed 2 of 53 lines. The other 51 lines were preserved without timestamps. Singing and language switches remain difficult for this speech-trained checkpoint. Use an isolated vocal stem with its original time offsets if available, and check the result by listening. [CLI alignment instructions](../CLI_GUIDE.md#forced-alignment-and-subtitle-checks)

The [shared-gist technology review](TRANSCRIPTION_TOOL_REVIEW.md) identifies CrispASR's standalone text-to-audio alignment as the first CLI candidate and Subtitle Edit as a waveform review tool.
