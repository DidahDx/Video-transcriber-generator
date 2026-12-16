from pathlib import Path

ENGINE_DISTRIBUTION = "faster-whisper"
DEFAULT_MODEL = "medium"
MODEL_COMMIT_LENGTH = 40
MODEL_FILES = ("config.json", "model.bin", "tokenizer.json", "preprocessor_config.json")
VOCABULARY_PATTERN = "vocabulary.*"
MODEL_FILE_PATTERNS = (*MODEL_FILES, VOCABULARY_PATTERN)
DEFAULT_MODEL_CACHE = Path(".cache/models")
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"
DEFAULT_CPU_THREADS = 4
SUPPORTED_DEVICES = ("cpu", "cuda", "auto")
BEAM_SIZE = 5
VAD_MODEL_FILENAME = "silero_vad_v6.onnx"
VAD_MIN_SILENCE_MS = 500
SONG_SILENCE_THRESHOLD_SECONDS = 2.0
LOW_AVERAGE_LEVEL_DBFS = -45
WORD_TIMING_METHOD = "whisper_cross_attention_dtw"
SEGMENT_TIMING_METHOD = "provider_segment_and_word_envelope"
SEGMENT_ENVELOPE_WARNING = (
    "Some segment boundaries were expanded to contain the engine's word timings."
)
SILENT_AUDIO_WARNING = "Selected audio is digitally silent; no speech was transcribed."
NO_SPEECH_WARNING = "No speech detected. Check the selected audio track and language."
VAD_REMOVED_ALL_WARNING = (
    "The speech filter retained no audio. For singing or speech over music, retry with --no-vad."
)
UNCERTAIN_TIMING_WARNING = "Some words have missing or zero-duration timing; review the audio."
LOW_LEVEL_WARNING = "Selected audio has a very low average level; review quiet speech."
INFERENCE_AUDIO_BLOCK_SECONDS = 60
DEFAULT_WINDOW_SECONDS = 120
MIN_WINDOW_SECONDS = 10
WINDOW_CONTEXT_SECONDS = 2
WINDOW_CUT_SEARCH_SECONDS = 2
WINDOW_CUT_PROBE_SECONDS = 0.1
SEAM_WORD_OVERLAP_FRACTION = 0.5
