from dataclasses import replace
from pathlib import Path

from transcriber.alignment.acoustics import load_acoustic_model
from transcriber.alignment.anchors import Anchors
from transcriber.alignment.constants import (
    ALIGNMENT_LANGUAGE,
    MAX_ALIGNMENT_SECONDS,
    MAX_ASR_SEGMENT_SECONDS,
    MODEL_REPO,
    MODEL_REVISION,
    TIMING_METHOD,
    USER_LINE_TIMING_METHOD,
)
from transcriber.alignment.text import EncodedText, ReferenceText
from transcriber.audio.constants import SAMPLE_RATE
from transcriber.audio.range_statistics import report_selected_audio
from transcriber.audio.statistics import analysis_signal
from transcriber.diagnostics.messages import (
    ALIGNMENT_FAILED,
    ALIGNMENT_LANGUAGE_UNSUPPORTED,
    ALIGNMENT_LIMIT,
)
from transcriber.errors import TranscriptionError
from transcriber.transcription.pcm import open_prepared_audio
from transcriber.transcription.quality import quality_warnings
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcription.windows import SampleRange, selected_audio_range
from transcriber.transcripts.models import Segment, Transcript
from transcriber.transcripts.provenance import METHOD_ALIGNED_TEXT
from transcriber.transcripts.validation import validate_transcript

ALIGNMENT_LOW_EVIDENCE = "Some lines could not be timed confidently. Review the alignment report."
REVIEWED_TIMING_PARTIAL = "Some lines have no supplied timing and remain untimed."
ASR_ALIGNMENT_PARTIAL = "Some segments kept their original Whisper word timings."


def record_alignment(transcript: Transcript, total: int, aligned: int, unit: str) -> dict:
    transcript.alignment = {
        "method": TIMING_METHOD,
        "model": MODEL_REPO,
        "revision": MODEL_REVISION,
        "model_loaded": True,
        "unit": unit,
        "aligned": aligned,
        "total": total,
    }
    return transcript.alignment


def align_groups(model, audio, selected: SampleRange, lines: list[str]) -> list:
    encoded = EncodedText()
    for line in lines:
        encoded.add_line(line, model.vocab)
    if not encoded.targets:
        return [[] for _ in lines]
    try:
        scores, centers = model.emissions(audio, selected)
        return encoded.align(scores, centers, model.vocab, selected)
    except TranscriptionError:
        raise
    except Exception as error:
        raise TranscriptionError(ALIGNMENT_FAILED) from error


def refine_asr_timings(
    transcript: Transcript, audio_path: Path, settings: RecognitionSettings, progress
) -> Transcript:
    if not transcript.segments:
        return transcript
    if transcript.language != ALIGNMENT_LANGUAGE:
        raise TranscriptionError(ALIGNMENT_LANGUAGE_UNSUPPORTED)
    progress.update("aligning", "Refining English word timings with local forced alignment…")
    model = load_acoustic_model(settings.model_dir)
    aligned = 0
    with open_prepared_audio(audio_path) as audio:
        for index, segment in enumerate(transcript.segments):
            if not 0 < segment.end - segment.start <= MAX_ASR_SEGMENT_SECONDS:
                continue
            start = min(audio.getnframes(), round(segment.start * SAMPLE_RATE))
            end = min(audio.getnframes(), round(segment.end * SAMPLE_RATE))
            if start >= end:
                continue
            (words,) = align_groups(model, audio, SampleRange(start, end), [segment.text])
            if words:
                transcript.segments[index] = replace(
                    segment, words=words, timing_method=TIMING_METHOD
                )
                aligned += 1
    transcript.engine["forced_alignment"] = aligned > 0
    if aligned == len(transcript.segments):
        transcript.engine["word_timing_method"] = TIMING_METHOD
    transcript.warnings = quality_warnings(
        transcript.audio, transcript.segments, vad_removed_all=False
    )
    record_alignment(transcript, len(transcript.segments), aligned, "segments")
    if aligned != len(transcript.segments):
        transcript.warnings.append(ASR_ALIGNMENT_PARTIAL)
    validate_transcript(transcript)
    return transcript


def reference_segments(texts: list[str], groups: list, reviewed: dict) -> tuple[list, list]:
    segments, lines = [], []
    for index, (text, words) in enumerate(zip(texts, groups, strict=True)):
        if index in reviewed:
            span = reviewed[index]
            start, end = span.start / SAMPLE_RATE, span.end / SAMPLE_RATE
            method = USER_LINE_TIMING_METHOD
        else:
            start, end = (words[0].start, words[-1].end) if words else (None, None)
            method = TIMING_METHOD
        lines.append({"text": text, "start": start, "end": end})
        if start is not None:
            segments.append(Segment(start, end, text, words, timing_method=method))
    return segments, lines


def align_reference(
    audio_path: Path,
    source: dict,
    metadata: dict,
    settings: RecognitionSettings,
    reference: ReferenceText,
    progress,
    *,
    anchors: Anchors | None = None,
) -> Transcript:
    with open_prepared_audio(audio_path) as audio:
        selected = selected_audio_range(audio.getnframes(), settings)
        if selected.seconds > MAX_ALIGNMENT_SECONDS:
            raise TranscriptionError(ALIGNMENT_LIMIT)
        progress.update("aligning", "Aligning supplied English text to the audio locally…")
        if selected.start or settings.end_seconds is not None:
            metadata = report_selected_audio(audio, metadata, selected.start, selected.end)
        reviewed = anchors.reviewed_intervals(selected) if anchors and anchors.reviewed else {}
        sections = (
            list(anchors.sections(selected, reference.lines))
            if anchors and not reviewed
            else [(selected, reference.lines)]
        )
        silent = analysis_signal(metadata)["digitally_silent"]
        if silent or reviewed:
            groups = [[] for _ in reference.lines]
        else:
            model = load_acoustic_model(settings.model_dir)
            groups = [
                words
                for section, texts in sections
                for words in align_groups(model, audio, section, texts)
            ]
    segments, lines = reference_segments(reference.lines, groups, reviewed)
    warnings = list(metadata["warnings"])
    if len(segments) != len(lines):
        warnings.append(REVIEWED_TIMING_PARTIAL if reviewed else ALIGNMENT_LOW_EVIDENCE)
    generation = {
        "method": METHOD_ALIGNED_TEXT,
        "audio_transcribed": False,
        "caption_attempted": False,
        "text_origin": "supplied_text",
        "reference_sha256": reference.sha256,
    }
    transcript = Transcript(
        source, metadata, {}, ALIGNMENT_LANGUAGE, None, segments, warnings, generation=generation
    )
    report = record_alignment(transcript, len(lines), len(segments), "lines")
    report.update(lines=lines, model_loaded=not (silent or reviewed))
    if reviewed:
        report.update(method=USER_LINE_TIMING_METHOD, model=None, revision=None)
    if anchors:
        report["anchor_sha256"] = anchors.sha256
        report["anchor_count"] = len(anchors.starts)
    validate_transcript(transcript)
    return transcript
