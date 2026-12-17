import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from transcriber.alignment.anchors import read_anchors
from transcriber.alignment.service import align_reference, refine_asr_timings
from transcriber.alignment.text import read_reference
from transcriber.audio.constants import PREPARED_AUDIO_FILENAME, RUMBLE_AUDIO_FILENAME
from transcriber.audio.enhancement import filter_rumble
from transcriber.audio.prepare import prepare_audio
from transcriber.cli.source_selection import retrieve_requested_youtube_captions
from transcriber.exporting.naming import RunIdentity, new_run, output_name
from transcriber.exporting.paths import export_paths, safe_name, validate_output_paths
from transcriber.exporting.writer import export_transcript
from transcriber.ingestion.constants import DEFAULT_WORK_PREFIX, MIB
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits
from transcriber.providers.gemini.constants import PROVIDER
from transcriber.transcription.service import transcribe_audio
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import METHOD_AUDIO
from transcriber.vocals.separator import require_separator_file
from transcriber.vocals.service import plan_song


@dataclass
class JobResult:
    transcript: Transcript
    paths: list[Path]


def preflight_outputs(args) -> None:
    if args.name:
        safe_name(args.name)


def recognition_settings(args) -> RecognitionSettings:
    return RecognitionSettings(
        model=args.model,
        model_dir=args.model_dir,
        language=args.language,
        device=args.device,
        compute_type=args.compute_type,
        cpu_threads=args.cpu_threads,
        vad=not (args.no_vad or args.song),
        song=args.song,
        song_silence_guard=args.song_silence_guard,
        initial_prompt=args.initial_prompt,
        hotwords=args.hotwords,
        window_seconds=args.window_seconds,
        start_seconds=args.start_seconds or 0,
        end_seconds=args.end_seconds,
        model_revision=args.model_revision,
        mixed_language=args.mixed_language,
    )


def transcribe_source_audio(args, workdir: Path, limits: InputLimits, progress) -> Transcript:
    reference = read_reference(args.align_text) if args.align_text else None
    anchors = (
        read_anchors(args.alignment_anchors, len(reference.lines))
        if args.alignment_anchors
        else None
    )
    if args.detect_vocals:
        require_separator_file(args.model_dir)
    source = resolve_source(args.source, workdir, limits, progress, args.direct_url)
    progress.update("fingerprinting", "Fingerprinting source media…")
    metadata = source.metadata()
    prepared = workdir / PREPARED_AUDIO_FILENAME
    audio = prepare_audio(
        source.path,
        prepared,
        args.audio_stream,
        args.max_duration,
        progress,
        hls_playback_duration=source.hls_playback_duration,
    )
    settings = recognition_settings(args)
    vocal_plan = None
    if args.detect_vocals:
        vocal_plan = plan_song(
            source.path,
            prepared,
            args.audio_stream,
            args.max_duration,
            source.hls_playback_duration,
            settings,
            progress,
        )
    if args.reduce_rumble:
        progress.update("enhancing_audio", "Reducing low-frequency rumble…")
        filtered = workdir / RUMBLE_AUDIO_FILENAME
        audio["enhancement"] = filter_rumble(prepared, filtered)
        prepared = filtered
    if reference:
        return align_reference(
            prepared, metadata, audio, settings, reference, progress, anchors=anchors
        )
    if args.provider == PROVIDER:
        from transcriber.providers.gemini.service import transcribe

        return transcribe(
            prepared,
            metadata,
            audio,
            settings,
            progress,
            args.profile,
            browser=args.progress == "json" or getattr(args, "review_in_browser", False),
        )
    transcript = transcribe_audio(
        prepared, metadata, audio, settings, progress, vocal_plan=vocal_plan
    )
    return (
        refine_asr_timings(transcript, prepared, settings, progress) if args.align else transcript
    )


def process_source(args, workdir: Path, run: RunIdentity, progress) -> JobResult:
    limits = InputLimits(
        int(args.max_download_mb * MIB),
        args.max_duration,
        args.download_timeout,
        args.allow_private_network,
    )
    if args.youtube_captions:
        transcript = retrieve_requested_youtube_captions(args, workdir, limits, progress)
    else:
        transcript = transcribe_source_audio(args, workdir, limits, progress)
    if transcript.generation["method"] == METHOD_AUDIO:
        transcript.generation.update(
            audio_transcribed=not transcript.engine.get("inference_skipped", False),
            selection="audio_only" if args.audio_only else "audio_default",
            caption_fallback_reason=None,
            caption_attempted=False,
        )
    name = output_name(run, transcript.source, args.name, transcript.generation["method"])
    validate_output_paths(export_paths(args.output_dir, name, args.formats), args.overwrite)
    transcript.run = run.metadata(name, args.name)
    progress.update("exporting", "Writing timestamped transcript files…")
    paths = export_transcript(transcript, args.output_dir, name, args.formats, args.overwrite)
    return JobResult(transcript, paths)


def run_job(
    args, progress, *, on_prepared_audio: Callable[[Path], None] | None = None
) -> JobResult:
    run = new_run()
    preflight_outputs(args)
    if args.work_dir:
        args.work_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=DEFAULT_WORK_PREFIX, dir=args.work_dir) as temporary:
        directory = Path(temporary)
        result = process_source(args, directory, run, progress)
        if on_prepared_audio is not None and not args.youtube_captions:
            on_prepared_audio(directory / PREPARED_AUDIO_FILENAME)
        return result
