from transcriber.transcripts.models import Transcript
from transcriber.transcripts.provenance import METHOD_ALIGNED_TEXT, METHOD_AUDIO, METHOD_GEMINI


def speech_outcome(transcript: Transcript) -> dict:
    method = transcript.generation["method"]
    segment_count = len(transcript.segments)
    if method not in (METHOD_AUDIO, METHOD_GEMINI):
        reason = "supplied_text" if method == METHOD_ALIGNED_TEXT else "caption_retrieval"
        return {"status": "not_applicable", "reason": reason, "segment_count": segment_count}
    if segment_count:
        return {"status": "recognized", "reason": None, "segment_count": segment_count}
    if transcript.engine.get("inference_skipped"):
        reason = "digital_silence"
    elif transcript.engine.get("vad") and transcript.engine.get("duration_after_vad_seconds") == 0:
        reason = "vad_removed_all"
    else:
        reason = "no_recognized_segments"
    return {"status": "no_speech", "reason": reason, "segment_count": segment_count}
