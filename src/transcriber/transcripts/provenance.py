METHOD_GEMINI = "gemini-asr"
METHOD_AUDIO = "audio-asr"
METHOD_ALIGNED_TEXT = "text-aligned"
METHOD_YOUTUBE = "youtube-captions"
METHOD_YOUTUBE_AUTO = "youtube-auto-captions"
METHOD_LABELS = {
    METHOD_GEMINI: "Gemini Transcribe 1 (Google)",
    METHOD_AUDIO: "Local audio speech recognition",
    METHOD_ALIGNED_TEXT: "Supplied text aligned to local audio",
    METHOD_YOUTUBE: "YouTube provided captions (non-ASR track)",
    METHOD_YOUTUBE_AUTO: "YouTube automatic captions",
}


def audio_generation() -> dict:
    return {"method": METHOD_AUDIO, "audio_transcribed": True}


def generation_label(generation: dict) -> str:
    return METHOD_LABELS.get(generation.get("method"), "Unknown generation method")
