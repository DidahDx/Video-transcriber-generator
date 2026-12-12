import tempfile
from dataclasses import dataclass
from pathlib import Path

from transcriber.audio.constants import PREPARED_AUDIO_FILENAME
from transcriber.audio.prepare import prepare_audio
from transcriber.cli.source_selection import preferred_youtube_transcript
from transcriber.exporting.naming import RunIdentity, new_run, output_name
from transcriber.exporting.paths import export_paths, safe_name, validate_output_paths
from transcriber.exporting.writer import export_transcript
from transcriber.ingestion.constants import DEFAULT_WORK_PREFIX, MIB
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits
from transcriber.transcription.service import transcribe_audio
from transcriber.transcription.settings import RecognitionSettings
from transcriber.transcripts.models import Transcript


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
        vad=not args.no_vad,
        initial_prompt=args.initial_prompt,
    )


def transcribe_source_audio(args, workdir: Path, limits: InputLimits, progress) -> Transcript:
    source = resolve_source(args.source, workdir, limits, progress, args.direct_url)
    progress.update("fingerprinting", "Fingerprinting source media…")
    metadata = source.metadata()
    prepared = workdir / PREPARED_AUDIO_FILENAME
    audio = prepare_audio(source.path, prepared, args.audio_stream, args.max_duration, progress)
    return transcribe_audio(prepared, metadata, audio, recognition_settings(args), progress)


def process_source(args, workdir: Path, run: RunIdentity, progress) -> JobResult:
    limits = InputLimits(
        int(args.max_download_mb * MIB),
        args.max_duration,
        args.download_timeout,
        args.allow_private_network,
    )
    transcript, fallback_reason = preferred_youtube_transcript(args, workdir, limits, progress)
    if transcript is None:
        transcript = transcribe_source_audio(args, workdir, limits, progress)
        transcript.generation.update(
            audio_transcribed=not transcript.engine.get("inference_skipped", False),
            selection="audio_only" if args.audio_only else "audio_fallback",
            caption_fallback_reason=fallback_reason,
            caption_attempted=fallback_reason is not None,
        )
        if not args.audio_only and fallback_reason is None:
            transcript.generation["selection"] = "audio_default"
    name = output_name(run, transcript.source, args.name, transcript.generation["method"])
    validate_output_paths(export_paths(args.output_dir, name, args.formats), args.overwrite)
    transcript.run = run.metadata(name, args.name)
    progress.update("exporting", "Writing timestamped transcript files…")
    paths = export_transcript(transcript, args.output_dir, name, args.formats, args.overwrite)
    return JobResult(transcript, paths)


def run_job(args, progress) -> JobResult:
    run = new_run()
    preflight_outputs(args)
    if args.work_dir:
        args.work_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=DEFAULT_WORK_PREFIX, dir=args.work_dir) as temporary:
        return process_source(args, Path(temporary), run, progress)
