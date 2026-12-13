SAMPLE_RATE = 16000
PCM_SAMPLE_WIDTH = 2
PCM_CHANNELS = 1
PCM_LAYOUT = "mono"
PCM_FORMAT = "s16"
PCM_DTYPE = "<i2"
PCM_SCALE = 32768.0
NEAR_FULL_SCALE_THRESHOLD = 0.999
LOW_LEVEL_POWER_THRESHOLD = 1e-6
MAX_BACKWARD_JUMP_SECONDS = 0.1
CONTAINER_DURATION_TOLERANCE_SECONDS = 0.1
MPEGTS_DEMUXER = "mpegts"
HLS_CLOCK_RESET_SECONDS = 10
HLS_PLAYBACK_DURATION_TOLERANCE_SECONDS = 1.0
HLS_CLOCK_RECONSTRUCTED_WARNING = (
    "Twitch HLS clock resets were reconciled against the advertised playback duration."
)
DECIBEL_MULTIPLIER = 20
DECIBEL_ROUND_DIGITS = 2
SECONDS_ROUND_DIGITS = 3
PREPARED_AUDIO_FILENAME = "audio.wav"
RUMBLE_AUDIO_FILENAME = "audio-rumble-reduced.wav"
RUMBLE_CUTOFF_HZ = 80
RUMBLE_FILTER_POLES = 2
ENHANCEMENT_BLOCK_FRAMES = 32_768
MISSING_TIMESTAMPS_WARNING = "Audio frame timestamps were missing; sample positions were used."
ALLOWED_MEDIA_PROTOCOLS = ("file",)
ALLOWED_MEDIA_DEMUXERS = (
    "mov",
    "mp4",
    "m4a",
    "3gp",
    "3g2",
    "mj2",
    "matroska",
    "webm",
    "wav",
    "mp3",
    "aac",
    "flac",
    "ogg",
    "aiff",
    "asf",
    "mpeg",
    MPEGTS_DEMUXER,
)
