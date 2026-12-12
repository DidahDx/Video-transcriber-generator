import json
from pathlib import Path

from tests.reference_audio.constants import REPORT_DIRECTORY, VAD_MODES
from tests.reference_audio.metrics import score_reference
from transcriber.exporting.naming import new_run
from transcriber.transcripts.models import Segment, Transcript, Word
from transcriber.transcripts.provenance import METHOD_AUDIO
from transcriber.transcripts.validation import validate_transcript


def read_transcript(path: Path) -> Transcript:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("complete") or data.get("engine", {}).get("name") != "faster-whisper":
        raise ValueError("Expected a complete generated ASR artifact, not reference text")
    if data.get("generation", {}).get("method", METHOD_AUDIO) != METHOD_AUDIO:
        raise ValueError("Caption artifacts cannot be used as audio-inference benchmarks")
    segments = [
        Segment(
            s["start"],
            s["end"],
            s["text"],
            [Word(**w) for w in s["words"]],
            s.get("avg_logprob"),
            s.get("no_speech_probability"),
            s.get("provider_start"),
            s.get("provider_end"),
        )
        for s in data["segments"]
    ]
    transcript = Transcript(
        data["source"],
        data["audio"],
        data["engine"],
        data["language"],
        data["language_probability"],
        segments,
        data.get("warnings", []),
    )
    validate_transcript(transcript)
    return transcript


def evaluate_artifacts(case, directory: Path, vad_selection: str):
    modes = VAD_MODES if vad_selection == "both" else {vad_selection: VAD_MODES[vad_selection]}
    results = {}
    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for mode in modes:
        paths = sorted(
            directory.glob(f"transcript_*_youtube_{case['id']}_*reference-vad-{mode}_*.json")
        )
        if not paths:
            raise ValueError(f"No actual generated artifact for {case['id']} / VAD {mode}")
        path = paths[-1]
        transcript = read_transcript(path)
        if transcript.source["id"] != case["id"]:
            raise ValueError("Generated artifact source does not match this reference case")
        report = {
            "case_id": case["id"],
            "evaluation_mode": "saved_generated_artifact",
            "original_export": str(path),
            "engine": transcript.engine,
            **score_reference(case, transcript),
        }
        report_path = REPORT_DIRECTORY / f"rescore_{case['id']}_{mode}_{new_run().run_id}.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        results[mode] = {
            "report": report,
            "report_path": report_path,
            "transcript": transcript,
            "paths": [path.with_suffix(ext) for ext in (".txt", ".json", ".srt", ".vtt")],
        }
    return {"case": case, "results": results}
