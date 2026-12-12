from pathlib import Path

ENGINE_DISTRIBUTION = "faster-whisper"
DEFAULT_MODEL = "small"
DEFAULT_MODEL_CACHE = Path(".cache/models")
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"
DEFAULT_CPU_THREADS = 4
SUPPORTED_DEVICES = ("cpu", "cuda", "auto")
BEAM_SIZE = 5
VAD_MIN_SILENCE_MS = 500
LOW_AVERAGE_LEVEL_DBFS = -45
WORD_TIMING_METHOD = "whisper_cross_attention_dtw"
SEGMENT_TIMING_METHOD = "provider_segment_and_word_envelope"
SEGMENT_ENVELOPE_WARNING = (
    "Some segment boundaries were expanded to contain the engine's word timings."
)
SILENT_AUDIO_WARNING = "Selected audio is digitally silent; no speech was transcribed."
NO_SPEECH_WARNING = "No speech detected. Check the selected audio track and language."
UNCERTAIN_TIMING_WARNING = "Some words have missing or zero-duration timing; review the audio."
LOW_LEVEL_WARNING = "Selected audio has a very low average level; review quiet speech."
INFERENCE_AUDIO_BLOCK_SECONDS = 60
