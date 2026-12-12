# Optimizing audio analysis and transcript timestamps

Implementation update: measured song/spoken benchmarks and the explicit YouTube caption command are documented in [YOUTUBE_TRANSCRIPTS.md](docs/YOUTUBE_TRANSCRIPTS.md). Current CLI flags are in [CLI_GUIDE.md](CLI_GUIDE.md); engine selection is in [FREE_TRANSCRIPTION_ENGINES.md](docs/FREE_TRANSCRIPTION_ENGINES.md). The original candidate research below is not a claim that those backends are installed.

Research update: 12 December 2026. Recommendations below are implementation and benchmark decisions, not measured results from this project.

## Recommended method

Use **speech detection → speech recognition → word alignment → optional speaker attribution → subtitle grouping**. Preserve source timing throughout. This separates three questions: what was said, when it was said, and who spoke.

WhisperX is the practical first baseline because it integrates these stages. Its paper describes voice activity detection and forced phoneme alignment for long-form word timing. This establishes the method, not universal superiority on new recordings. [WhisperX paper](https://arxiv.org/abs/2303.00747)

Forced alignment matches supplied text to audio. It must not be used as proof that the supplied text is correct. Evaluate recognition errors separately from timestamp errors, and expose missing or questionable alignment instead of manufacturing timing.

## Expanded engine shortlist

| Candidate | Verified feature | Role in evaluation |
| --- | --- | --- |
| WhisperX | Speech detection, transcription, word alignment, optional diarization | First integrated precision baseline |
| Qwen3-ASR + Qwen3-ForcedAligner | Separate recognition and alignment; aligner supports word/character timing, up to five-minute inputs in 11 languages | Modern alternative where both ASR and alignment support the language |
| NVIDIA Parakeet TDT 0.6B v3 | Multilingual ASR across 25 European languages, with timestamp-capable inference examples | Efficiency candidate for supported languages |
| whisper.cpp | Apple Silicon acceleration including Metal and optional Core ML; experimental word timing | Local Mac efficiency candidate, with timing evaluated independently |
| Deepgram Nova-3 | Word timing and optional speakers; multilingual recognition and language hints | Hosted baseline for low operational overhead |
| AssemblyAI | Word/utterance timing, optional speakers, SRT/VTT export | Additional hosted comparison if initial baselines disappoint |

Primary sources: [WhisperX](https://github.com/m-bain/whisperX), [Qwen model card](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B-hf), [NVIDIA model card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Deepgram word output](https://developers.deepgram.com/docs/pre-recorded-audio), [Deepgram multilingual behavior](https://developers.deepgram.com/docs/nova-3-language-prompting), [AssemblyAI speaker output](https://www.assemblyai.com/docs/pre-recorded-audio/label-speakers), [AssemblyAI exports](https://www.assemblyai.com/docs/pre-recorded-audio/export-transcripts-as-srt-vtt-or-text).

ASR language support and alignment language support are separate requirements. Do not assume a recognizer's multilingual coverage extends to its aligner. Verify English, Kiswahili, code-switching, or other requested languages individually before selecting an engine. The user's target languages are not yet specified.

## Quality and efficiency decisions

1. **Decode once, preserve the source.** Keep the original and derive engine-compatible audio without repeated lossy encoding. Use the engine's required sample rate rather than a universal setting. Audio quality lost in the recording cannot be restored by resampling.
2. **Choose the right track.** Video can contain multiple audio tracks or separate microphone/game tracks. Show track names/languages and allow selection. Preserve isolated voice channels where available. Never assume stereo channels represent different speakers.
3. **Measure before filtering.** Generate waveform peaks and signal statistics, silence intervals and likely speech intervals. FFmpeg provides `astats`, `silencedetect` and loudness analysis; low signal level alone does not identify speech or prove audio is missing. [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)
4. **Use conservative speech detection.** Retain padding around detected speech and test soft voices/short replies. Check what gets discarded so efficiency does not come at the cost of missing quiet speech.
5. **Keep preprocessing conditional.** Clean audio follows the shortest path. Test denoising or voice separation only on difficult intervals. Compare recognition against the original; enhanced audio may sound better without improving transcription. Do not apply time stretching or remove silence without a reversible timeline map.
6. **Batch within memory limits.** Keep models warm in the worker and use bounded batching. Cache decoding and analysis. Re-run only failed or reviewed intervals. Include engine version, model revision, language and options in cache keys.
7. **Use a second pass selectively.** Retry flagged intervals with more context or an alternative engine; do not pay for two complete transcriptions by default. Provider confidence, repetition, speech/text mismatch and failed alignment are review signals, not calibrated certainty.
8. **Keep speakers optional.** Skip diarization for single-speaker work unless requested. Preserve overlap and unknown labels. Never imply that speaker clustering establishes a person's name.

WhisperX documents overlap, speaker and alignment limitations. Automated cleanup must preserve uncertainty rather than hide it. [WhisperX limitations](https://github.com/m-bain/whisperX#limitations-%EF%B8%8F)

## Timestamp integrity

- Store numerical start/end offsets in seconds against the original playable media. Round only when rendering or exporting.
- Store word timing separately from sentence/subtitle cues. Word times support highlighting; cues group words into readable subtitles.
- Track both decoded audio offsets and its start offset in the video container. Account for nonzero stream start times. Validate playback synchronization near the beginning and end.
- For every chunk retain its original offset. If a word begins 2.4 seconds into a chunk starting at 600 seconds, its original-audio start is 602.4 seconds before any audio/video offset adjustment.
- For extracted speech pieces use an interval map, not just one chunk offset. Merge overlap duplicates using time and text; never deduplicate repeated phrases globally.
- Do not shift later timestamps when speech is absent or an interval fails. Retain gaps and mark partial coverage.
- Missing word times remain null with segment timing available. Reject negative, inverted and out-of-duration boundaries; flag anomalies for review instead of silently clamping them.
- Sentence and subtitle grouping should follow punctuation, pauses, speakers and configurable reading limits. Long pauses should not be filled with a continuous subtitle.
- After a text edit, mark affected word timing as needing realignment. Preserve the original machine result and do not silently assign old timings to inserted words.

## Practical benchmark

Start with a proposed 30–60 minute reference set covering clean speech, noisy streams, music, accents, language switches, silence, short responses and overlap. Add a multi-hour file for drift and chunk-join checks. These are test-set design targets, not results.

Compare WhisperX against one hardware-appropriate challenger and one hosted engine, then expand if needed. Measure normalized word error rate, missing speech, hallucinations in non-speech, median/p95 start and end boundary errors, unaligned-word rate, speaker error when enabled, processing time, memory and cost per hour. Include a manually checked timestamp subset and both raw and enhanced versions of noisy clips.

Use a provisional **p95 boundary-error target of 500 ms on clear, correctly recognized words** as a review criterion, not a promise. Report recognition errors and alignment coverage alongside it to avoid scoring only easy successful words. Assess noisy/overlap cases separately. No engine has yet been tested against this target.

Choose the least costly pipeline that meets the agreed accuracy and timing requirements on the target language/hardware. Do not rank engines using vendor speed or accuracy claims alone.
