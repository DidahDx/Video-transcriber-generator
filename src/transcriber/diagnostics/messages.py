from dataclasses import dataclass

EXIT_FAILURE = 1
EXIT_USAGE = 2
EXIT_CANCELLED = 130


@dataclass(frozen=True)
class ErrorMessage:
    code: str
    summary: str
    action: str
    exit_code: int = EXIT_FAILURE


VOCAL_MODEL_MISSING = ErrorMessage(
    "VOCAL_MODEL_MISSING",
    "The offline vocal separation model is missing.",
    "See Detect vocal sections in the Guide tab, or disable the option and retry.",
)
VOCAL_MODEL_INVALID = ErrorMessage(
    "VOCAL_MODEL_INVALID",
    "The vocal separation model did not pass its file integrity check.",
    "Replace the model with the exact download listed in the song vocal-scan setup guide.",
)
VOCAL_TRACK_LIMIT = ErrorMessage(
    "VOCAL_TRACK_LIMIT",
    "The recording exceeds the vocal scan's track duration limit.",
    "Use a shorter source or turn off Detect vocal sections.",
)
VOCAL_SEPARATION_FAILED = ErrorMessage(
    "VOCAL_SEPARATION_FAILED",
    "The local vocal separator could not analyze this track.",
    "Retry with a shorter source, or turn off Detect vocal sections to use standard Song mode.",
)

FILE_NOT_FOUND = ErrorMessage(
    "FILE_NOT_FOUND",
    "The media file could not be found.",
    "Check the file path and quote paths that contain spaces.",
    EXIT_USAGE,
)
SOURCE_UNSUPPORTED = ErrorMessage(
    "SOURCE_UNSUPPORTED",
    "This source is not supported.",
    "Use a local file, file:// URL, YouTube, Twitch or TikTok link or direct media URL.",
    EXIT_USAGE,
)
URL_INVALID = ErrorMessage(
    "URL_INVALID",
    "The media URL could not be read.",
    "Use an HTTP(S) URL with a hostname and no embedded username/password.",
    EXIT_USAGE,
)
URL_ESCAPED = ErrorMessage(
    "URL_ESCAPED",
    "The media URL contains backslashes.",
    "Copy the link from the browser address bar and put it in quotes. "
    "Leave :, ., ? and = unescaped.",
    EXIT_USAGE,
)
NETWORK_BLOCKED = ErrorMessage(
    "NETWORK_BLOCKED",
    "The URL points to a non-public network address.",
    "Use a public URL, or --allow-private-network for a trusted local server.",
)
NETWORK_FAILED = ErrorMessage(
    "NETWORK_FAILED",
    "The media could not be downloaded.",
    "Check your connection and URL access, then try again.",
)
URL_NOT_MEDIA = ErrorMessage(
    "URL_NOT_MEDIA",
    "The URL returned a web page instead of media.",
    "Use a YouTube, Twitch or TikTok watch link or a direct audio/video file URL.",
)
ACCESS_DENIED = ErrorMessage(
    "ACCESS_DENIED",
    "The media server did not allow this download.",
    "Check that the media is accessible, or provide an authorized local copy.",
)
MEDIA_UNAVAILABLE = ErrorMessage(
    "MEDIA_UNAVAILABLE",
    "The online media could not be found.",
    "Check the link; deleted or expired media needs a local copy.",
)
RATE_LIMITED = ErrorMessage(
    "RATE_LIMITED",
    "The media server is limiting requests.",
    "Wait before retrying, or use a local copy.",
)
TIKTOK_SHARE_FAILED = ErrorMessage(
    "TIKTOK_SHARE_FAILED",
    "The TikTok share link did not lead to a video.",
    "Paste the full TikTok video URL containing /@username/video/ and the numeric video ID.",
)
REDIRECT_FAILED = ErrorMessage(
    "REDIRECT_FAILED",
    "The media URL could not be followed safely.",
    "Use the final HTTP(S) media URL and try again.",
)
SIZE_LIMIT = ErrorMessage(
    "SIZE_LIMIT",
    "The input exceeds the configured file-size limit.",
    "Use a smaller file or increase --max-download-mb if storage permits.",
)
DURATION_LIMIT = ErrorMessage(
    "DURATION_LIMIT",
    "The media exceeds the configured duration limit.",
    "Use a shorter recording or increase --max-duration if resources permit.",
)
LIVE_UNSUPPORTED = ErrorMessage(
    "LIVE_UNSUPPORTED",
    "This stream is live or still being processed.",
    "Try again after the stream is available as a completed recording.",
)
PLAYLIST_UNSUPPORTED = ErrorMessage(
    "PLAYLIST_UNSUPPORTED",
    "A playlist cannot be transcribed in one job.",
    "Provide the link to one completed video.",
    EXIT_USAGE,
)
EXTRACTION_FAILED = ErrorMessage(
    "EXTRACTION_FAILED",
    "The platform audio could not be retrieved.",
    "Check video access and the connection, then retry. If it persists, report this code "
    "and the source URL without credentials, or provide an authorized local copy.",
)
YOUTUBE_CAPTIONS_SOURCE = ErrorMessage(
    "YOUTUBE_CAPTIONS_SOURCE",
    "--youtube-captions requires a YouTube video URL.",
    "Supply a YouTube video link, or omit --youtube-captions to transcribe audio.",
    EXIT_USAGE,
)
YOUTUBE_CAPTIONS_UNAVAILABLE = ErrorMessage(
    "YOUTUBE_CAPTIONS_UNAVAILABLE",
    "No usable YouTube captions could be retrieved.",
    "Check the available caption languages and video access, or omit --youtube-captions "
    "to transcribe the audio.",
)
AUDIO_ENHANCEMENT_FAILED = ErrorMessage(
    "AUDIO_ENHANCEMENT_FAILED",
    "Rumble reduction could not produce audio on the original timeline.",
    "Turn off Reduce rumble or retry with the current project dependencies.",
)
DECODE_FAILED = ErrorMessage(
    "DECODE_FAILED",
    "The file could not be read as audio or video.",
    "Check that it plays correctly, or convert it to WAV, MP3 or MP4.",
)
NO_AUDIO = ErrorMessage(
    "NO_AUDIO", "This media has no audio track.", "Choose a recording that includes sound."
)
TRACK_MISSING = ErrorMessage(
    "TRACK_MISSING",
    "The selected audio track does not exist.",
    "Use --audio-stream 0 for the first audio track, or another available index.",
    EXIT_USAGE,
)
AUDIO_RANGE_INVALID = ErrorMessage(
    "AUDIO_RANGE_INVALID",
    "The requested range contains no valid audio samples or exceeds the source duration.",
    "Choose start and end times within the recording, with the end after the start.",
    EXIT_USAGE,
)
EMPTY_AUDIO = ErrorMessage(
    "EMPTY_AUDIO",
    "The selected track contains no readable audio samples.",
    "Choose another audio track or a playable recording.",
)
TIMELINE_BROKEN = ErrorMessage(
    "TIMELINE_BROKEN",
    "The audio timeline jumps backwards.",
    "Remux or re-export the recording before transcribing it.",
)
MODEL_FAILED = ErrorMessage(
    "MODEL_FAILED",
    "The speech model could not be loaded.",
    "Check the model name and first-download connection. For CPU, use "
    "--device cpu --compute-type int8; try --model tiny if memory is limited.",
)
MODEL_STORAGE = ErrorMessage(
    "MODEL_STORAGE",
    "There is not enough free space for the model weights.",
    "Free space in the model cache or choose a smaller model.",
)
MODEL_OFFLINE = ErrorMessage(
    "MODEL_OFFLINE",
    "This model is missing from the local cache and Hugging Face downloads are offline.",
    "Restart without HF_HUB_OFFLINE=1 to download the model, or choose a downloaded model.",
)
MODEL_CACHE_MISSING = ErrorMessage(
    "MODEL_CACHE_MISSING",
    "The model was not found in the selected cache.",
    "Run models list with the same model cache folder.",
    EXIT_USAGE,
)
MODEL_CACHE_UNSAFE = ErrorMessage(
    "MODEL_CACHE_UNSAFE",
    "The model cache contains paths outside the selected folder.",
    "Select an intact model cache and try again.",
    EXIT_USAGE,
)
MODEL_DOWNLOAD_FAILED = ErrorMessage(
    "MODEL_DOWNLOAD_FAILED",
    "The model files could not be retrieved from Hugging Face.",
    "Check the internet connection and access to the selected model, then retry.",
)
MODEL_DEVICE_UNAVAILABLE = ErrorMessage(
    "MODEL_DEVICE_UNAVAILABLE",
    "The selected CUDA device is unavailable.",
    "Choose CPU or Auto for transcription on this computer.",
)
INFERENCE_FAILED = ErrorMessage(
    "INFERENCE_FAILED",
    "Audio transcription could not be completed.",
    "Check language/device settings and available memory; try a smaller model.",
)
TIMESTAMP_INVALID = ErrorMessage(
    "TIMESTAMP_INVALID",
    "The engine returned inconsistent timestamps.",
    "Retry with another model. No completed transcript was exported.",
)
ALIGNMENT_MODEL_FAILED = ErrorMessage(
    "ALIGNMENT_MODEL_FAILED",
    "The local alignment model could not be loaded.",
    "Cache the model on a connected first run, then retry. Omit alignment to use Whisper timings.",
)
ALIGNMENT_FAILED = ErrorMessage(
    "ALIGNMENT_FAILED",
    "The local alignment pass could not be completed.",
    "Check the track and input range, then retry or omit alignment.",
)
ALIGNMENT_LANGUAGE_UNSUPPORTED = ErrorMessage(
    "ALIGNMENT_LANGUAGE_UNSUPPORTED",
    "The current forced aligner supports English audio and text.",
    "Use --align on an English recording, or omit alignment for this language.",
    EXIT_USAGE,
)
ALIGNMENT_TEXT_INVALID = ErrorMessage(
    "ALIGNMENT_TEXT_INVALID",
    "The alignment text file is empty, too large, or unreadable.",
    "Use a UTF-8 text file of at most 32 KiB with one English line per cue.",
    EXIT_USAGE,
)
ALIGNMENT_ANCHORS_INVALID = ErrorMessage(
    "ALIGNMENT_ANCHORS_INVALID",
    "The alignment anchors are invalid.",
    "Use increasing lyric line numbers and playback seconds within the selected range.",
    EXIT_USAGE,
)
ALIGNMENT_LIMIT = ErrorMessage(
    "ALIGNMENT_LIMIT",
    "The requested alignment exceeds the clip or text processing limit.",
    "Align matching text and audio excerpts of at most five minutes at a time.",
    EXIT_USAGE,
)
BUNDLE_INVALID = ErrorMessage(
    "BUNDLE_INVALID",
    "The transcript bundle is missing files or failed integrity checks.",
    "Use the original manifest and all matching exports in one directory.",
)
BUNDLE_VERSION_UNSUPPORTED = ErrorMessage(
    "BUNDLE_VERSION_UNSUPPORTED",
    "This manifest schema version is unsupported.",
    "Use a CLI version that can read this manifest.",
)
TRANSCRIPT_INVALID = ErrorMessage(
    "TRANSCRIPT_INVALID",
    "The transcript JSON could not be read as a complete timestamped result.",
    "Choose an original transcript JSON file from a completed run.",
)
TRANSCRIPT_VERSION_UNSUPPORTED = ErrorMessage(
    "TRANSCRIPT_VERSION_UNSUPPORTED",
    "This transcript schema version is unsupported.",
    "Use a CLI version that can read the original transcript.",
)
OUTPUT_NAME_INVALID = ErrorMessage(
    "OUTPUT_NAME_INVALID",
    "The output name has no usable characters.",
    "Set --name to a short name containing letters or numbers.",
    EXIT_USAGE,
)
OUTPUT_EXISTS = ErrorMessage(
    "OUTPUT_EXISTS",
    "A transcript output already exists.",
    "Use another --name or --output-dir, or --overwrite to replace it.",
)
OUTPUT_BUSY = ErrorMessage(
    "OUTPUT_BUSY",
    "An export with this output stem is locked.",
    "Wait for the active export or run again with a new name.",
)
OUTPUT_CONFLICT = ErrorMessage(
    "OUTPUT_CONFLICT",
    "An output path conflicts with source media or a symlink.",
    "Choose a different --name or --output-dir.",
)
IO_FAILED = ErrorMessage(
    "IO_FAILED",
    "A required file could not be read or written.",
    "Check directory permissions, available storage and file access.",
)
DEPENDENCY_MISSING = ErrorMessage(
    "DEPENDENCY_MISSING",
    "A required Python package is missing.",
    "Activate the project environment and run uv sync --extra dev.",
)
UNEXPECTED_FAILURE = ErrorMessage(
    "UNEXPECTED_FAILURE",
    "Transcription stopped unexpectedly.",
    "Retry once. If it persists, report this error code and the stage shown.",
)
