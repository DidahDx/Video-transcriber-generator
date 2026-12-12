# Free transcription engines by use case

Research date: 12 December 2026. “Free” here means local inference without per-minute API charges. Hardware, electricity, storage, model downloads and maintenance still have costs. Code licenses and model licenses are separate; inspect the exact checkpoint before distributing a product.

For the tools from the shared gist, see the [transcription tool review](TRANSCRIPTION_TOOL_REVIEW.md). It covers standalone alignment, subtitle review and accessible playback.

## Recommendation for this project

Prioritize local code and offline AI checkpoints. Keep hosted models at the bottom of the research list. The CLI must run inference locally, with no paid API key, per-transcription fees, or automatic cloud fallback.

Keep faster-whisper as the spoken-audio baseline. The measured song needs speech filtering disabled for coverage; evaluate a singing-capable recognizer for better wording and an alignment stage for precise subtitles. Different pipelines/settings are justified. A second recognizer is a candidate, not yet proven necessary for acceptable coverage on these cases; running every engine on every file is not justified.

There is no demonstrated universal winner. Only faster-whisper has been executed in this project. The other options below are research candidates, not measured winners on the supplied videos. A library/runtime and a recognition model are different things: moving the same Whisper checkpoint between runtimes primarily changes execution characteristics, not its training coverage.

YouTube-caption retrieval is also implemented, but is not another local ASR engine. Default YouTube jobs run local ASR. Use `--youtube-captions` to retrieve an existing track. See [YouTube research and selection](YOUTUBE_TRANSCRIPTS.md).

| Use case | First choice to evaluate | Why | Main limit |
| --- | --- | --- | --- |
| Spoken YouTube videos, interviews, studio tours | faster-whisper with a suitable Whisper checkpoint | Existing local implementation, word timing, configurable speech filtering, CPU/GPU inference | Small-model errors and noisy/specialist speech need evaluation |
| Songs and singing over music | Qwen3-ASR 0.6B/1.7B; compare against Whisper with speech filtering disabled | Model card explicitly includes singing and songs with background music | Not installed/tested here; supported-language and hardware requirements apply |
| Precise timestamps on recognized speech | WhisperX alignment, or Qwen3-ForcedAligner where suitable | Alignment matches recognized text to acoustic timing | Does not establish that recognized text is correct; singing is a separate validation case |
| Apple Silicon local inference | whisper.cpp with supported acceleration | Metal/Core ML paths target Apple hardware | Requires another runtime/model format; its word timing needs independent tests |
| High-throughput supported-language speech on a suitable server | NVIDIA Parakeet TDT v3 through NeMo or an evaluated supported runtime | Timestamp-capable model with 25 European languages | Language coverage is narrower; advertised long-input limits depend on hardware/attention mode |
| Low-latency streaming/embedded deployment | sherpa-onnx with a compatible streaming checkpoint | Streaming and offline ASR plus broad platform bindings | Runtime is not a single universal model; checkpoint capability/license varies |
| Meetings and multiple speakers | ASR plus pyannote community diarization | Speaker clustering is a separate task from recognition | Gated model access/terms and speaker errors; does not prove real identity |
| Heavy accompaniment masking vocals | Optional vocal separation, then ASR | Can isolate a vocal candidate for comparison | Extra compute; artifacts may worsen recognition; it is not itself transcription |

## Verified capabilities and sources

**faster-whisper / Whisper.** faster-whisper provides a CTranslate2 implementation with CPU/GPU options, word timing and Silero voice filtering. OpenAI's Whisper repository documents the model family and MIT licensing. Keeping the existing runtime avoids an unnecessary migration for ordinary speech, while larger checkpoints can be evaluated independently. Vendor throughput examples are not our machine's benchmark. [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Whisper](https://github.com/openai/whisper)

**Qwen3-ASR.** The model card lists speech, singing voice and songs with background music, with multilingual ASR coverage distinct from its aligner. The 0.6B and 1.7B checkpoints are candidates for the song case; the model license is Apache 2.0. Its separate aligner lists 11 languages and speech input, so singing alignment must not be presumed solved. These are documented capabilities, not proof it outperforms Whisper on this specific song. [Qwen3-ASR model card](https://huggingface.co/Qwen/Qwen3-ASR-1.7B), [Qwen3-ForcedAligner](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B)

**WhisperX.** It combines recognition, speech activity segmentation, forced alignment and optional speakers. Its documented limitations include overlapping speech, imperfect diarization, language-specific alignment and words without alignment. Use it as a timing pipeline to test, not a guarantee of word accuracy or song suitability. [WhisperX](https://github.com/m-bain/whisperX)

**whisper.cpp.** This runtime supports Apple Silicon acceleration, including Metal and optional Core ML encoder execution. Its repository labels word-level timing experimental. Evaluate latency/memory and timing on the target Mac before replacing the current adapter; changing runtimes alone does not establish improved lyric recognition. [whisper.cpp](https://github.com/ggml-org/whisper.cpp)

**Parakeet TDT v3.** NVIDIA's model card lists 25 European languages, word/segment timing and CC BY 4.0 terms. It distinguishes long-audio support by attention mode and hardware. It is a sensible supported-language throughput candidate, not a universal multilingual replacement. In particular, do not infer Kiswahili support from the word “multilingual.” [NVIDIA model card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3)

**sherpa-onnx.** Its Apache-2.0 runtime supports streaming/non-streaming recognition and multiple deployment platforms, with additional speech/audio tasks. Select a checkpoint for language, streaming mode and device; the engine license does not automatically cover every external model. [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)

**pyannote community-1.** This is a diarization pipeline rather than a replacement speech recognizer. Its model card states CC BY 4.0 and requires accepting access conditions; downloaded models can be used locally. Keep it optional, expose uncertain/overlapping speakers and never call clusters verified personal identities. [Model card](https://huggingface.co/pyannote/speaker-diarization-community-1)

**Vocal separation.** python-audio-separator provides a Python/CLI interface to multiple separation model families; its code license is MIT, while the chosen weights need their own review. The original Meta Demucs repository is archived, so it should not be selected on the assumption of active upstream maintenance. Preserve original audio and measure whether a separated vocal actually improves transcription. [audio-separator](https://github.com/nomadkaraoke/python-audio-separator), [license](https://github.com/nomadkaraoke/python-audio-separator/blob/main/LICENSE), [archived Demucs repository](https://github.com/facebookresearch/demucs)

## Should the project use multiple engines?

Use explicit routing before attempting automatic detection:

1. **Speech:** current local ASR, with speech filtering evaluated on the target recording type.
2. **Music/singing:** compare the existing `--no-vad` option against a singing-capable engine. Speech-oriented filtering can discard material a user expects to transcribe; do not hide that as successful lyric coverage.
3. **Timing refinement:** align the selected recognition result with an appropriate alignment model, retaining unknown boundaries and the original timeline.
4. **Speakers:** add optional diarization only when the task needs it.
5. **Difficult intervals:** consider a second recognizer or separated vocal selectively, preserving the original result and recording which engine produced each candidate.

These are proposed routes, not newly implemented CLI profiles. Currently only faster-whisper and `--no-vad` are available. Do not advertise `--engine qwen`, automatic music detection or vocal separation until they exist and pass tests.

A second ASR should be adopted when measured gains on singing/noisy material outweigh dependency, download, memory and maintenance costs. Alignment and diarization can be separate components without introducing a second recognizer for every recording. Keep a stable Transcript contract and optional adapters; avoid installing all heavy runtimes into the base CLI.

## Evidence and next selection gate

The song's filtering-on baseline recognized 43 normalized words and matched 0/7 timed anchors. Filtering retained just 23.008 of 178.771 seconds. With filtering off, all seven anchors matched, with 30.4% reference WER. Spoken speech matched all seven anchors at 2.43% WER with filtering on and 2.37% off. These are configuration-specific observations, not a universal engine ranking. See [reference-test instructions](REFERENCE_AUDIO_TESTS.md).

The supplied transcripts are user references with approximate segment times and possible wording errors, not manually verified word boundaries. Remove music/singing/applause annotations from ASR text scoring; test those event labels separately if that capability is implemented. Report coarse anchor coverage and reference WER with this caveat, never as a published universal accuracy ranking.

Before promoting another engine: run both cases and additional noisy/multilingual/overlap recordings; measure recognition, missing speech/lyrics, false words during instrumentals, alignment validity, runtime, memory, model-download size and license/access requirements. Preserve exact checkpoint/runtime/configuration in results. A downloaded caption track must never substitute for actual audio inference in this comparison.
