import json
import time
from pathlib import Path

from tests.reference_audio.constants import REPORT_DIRECTORY, VAD_MODES
from tests.reference_audio.metrics import score_reference
from transcriber.audio.prepare import prepare_audio
from transcriber.cli.bootstrap import prepare_runtime
from transcriber.errors import TranscriptionError
from transcriber.exporting.naming import new_run, output_name
from transcriber.exporting.writer import export_transcript
from transcriber.feedback.reporter import ProgressReporter
from transcriber.ingestion.resolve import resolve_source
from transcriber.ingestion.settings import InputLimits
from transcriber.transcription.service import transcribe_audio
from transcriber.transcription.settings import RecognitionSettings


def evaluate_variant(case, prepared, source, audio, settings, mode, feedback):
    started = time.monotonic()
    transcript = transcribe_audio(prepared, source, audio, settings, feedback)
    elapsed = time.monotonic() - started
    run = new_run()
    stem = output_name(run, source, f"reference-vad-{mode}")
    transcript.run = run.metadata(stem, f"reference-vad-{mode}")
    paths = export_transcript(
        transcript, REPORT_DIRECTORY, stem, ["txt", "json", "srt", "vtt"], False
    )
    feedback.update("evaluating", f"Evaluating reference: {case['id']}, VAD {mode}…")
    report = {
        "case_id": case["id"],
        "url": case["url"],
        "use_case": case["use_case"],
        "engine": transcript.engine,
        "duration_seconds": audio["duration_seconds"],
        "inference_seconds": elapsed,
        "output_paths": [str(path.resolve()) for path in paths],
        **score_reference(case, transcript),
    }
    report_path = REPORT_DIRECTORY / f"quality_{case['id']}_{mode}_{run.run_id}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return {"report": report, "report_path": report_path, "transcript": transcript, "paths": paths}


def evaluate_case(case: dict, workdir: Path, model: str, vad_selection: str) -> dict:
    prepare_runtime()
    modes = VAD_MODES if vad_selection == "both" else {vad_selection: VAD_MODES[vad_selection]}
    with ProgressReporter("plain") as feedback:
        source = resolve_source(case["url"], workdir, InputLimits(), feedback)
        prepared = workdir / "prepared.wav"
        audio = prepare_audio(source.path, prepared, 0, InputLimits().max_duration, feedback)
        metadata = source.metadata()
        results = {}
        for mode, vad in modes.items():
            settings = RecognitionSettings(model=model, language="en", vad=vad)
            try:
                results[mode] = evaluate_variant(
                    case, prepared, metadata, audio, settings, mode, feedback
                )
            except TranscriptionError as error:
                results[mode] = record_failed_variant(case, mode, error)
    return {"case": case, "results": results}


def record_failed_variant(case, mode, error):
    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIRECTORY / f"quality_{case['id']}_{mode}_{new_run().run_id}.json"
    report = {
        "case_id": case["id"],
        "profile": mode,
        "status": "failed",
        "error_code": error.message.code,
        "message": error.message.summary,
    }
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return {"error": report, "report_path": path}
