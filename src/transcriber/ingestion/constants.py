from transcriber import __version__
from transcriber.ingestion.social_sites import SOCIAL_SITES

MIB = 1024 * 1024
HASH_BLOCK_BYTES = MIB
DOWNLOAD_BLOCK_BYTES = MIB
DEFAULT_MAX_INPUT_MIB = 2048
DEFAULT_MAX_DURATION_SECONDS = 14400
CONNECT_TIMEOUT_SECONDS = 15
READ_TIMEOUT_SECONDS = 60
MAX_REDIRECTS = 5
DOWNLOAD_RETRIES = 2
DEFAULT_DOWNLOAD_DEADLINE_SECONDS = 900
HTTP_SCHEMES = frozenset({"http", "https"})
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
HTTP_ACCESS_DENIED = frozenset({401, 403})
HTTP_NOT_FOUND = frozenset({404, 410})
HTTP_RATE_LIMITED = 429
HTTP_SUCCESS_MIN = 200
HTTP_SUCCESS_MAX = 299
YOUTUBE_HOSTS = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"})
TWITCH_HOSTS = frozenset({"twitch.tv", "www.twitch.tv", "clips.twitch.tv"})
TIKTOK_EXTRACTOR = "TikTok"
TIKTOK_VIDEO_HOST = "www.tiktok.com"
TIKTOK_SHORT_HOSTS = frozenset({"vm.tiktok.com", "vt.tiktok.com"})
TIKTOK_HOSTS = TIKTOK_SHORT_HOSTS | {"tiktok.com", TIKTOK_VIDEO_HOST, "m.tiktok.com"}
PLATFORM_PROVIDERS = {
    **{
        host: provider
        for provider, site in SOCIAL_SITES.items()
        for host in site.hosts + site.short_hosts
    },
    **dict.fromkeys(YOUTUBE_HOSTS, "youtube"),
    **dict.fromkeys(TWITCH_HOSTS, "twitch"),
    **dict.fromkeys(TIKTOK_HOSTS, "tiktok"),
}
PLATFORM_HOSTS = frozenset(PLATFORM_PROVIDERS)
PLATFORM_QUERY_KEYS = {
    **{name: site.selectors for name, site in SOCIAL_SITES.items()},
    "youtube": ("v", "list", "index", "t", "start", "end"),
    "twitch": ("t", "video", "clip"),
    "tiktok": (),
}
MEDIA_EXTENSIONS = frozenset(
    {
        ".mp3",
        ".mp4",
        ".m4a",
        ".wav",
        ".flac",
        ".ogg",
        ".opus",
        ".webm",
        ".mkv",
        ".mov",
        ".aac",
        ".aiff",
        ".aif",
        ".wma",
        ".m4v",
        ".mpeg",
        ".mpg",
        ".ts",
    }
)
LOCAL_FILE_HOSTS = frozenset({"", "localhost"})
PLAYLIST_TYPES = frozenset({"playlist", "multi_video"})
UNFINISHED_LIVE_STATES = frozenset({"is_live", "is_upcoming", "post_live"})
PLATFORM_OUTPUT_TEMPLATE = "source.%(ext)s"
PLATFORM_AUDIO_FORMAT = "bestaudio/best"
HLS_DOWNLOAD_PROTOCOLS = frozenset({"m3u8", "m3u8_native"})
TWITCH_VOD_EXTRACTOR = "TwitchVod"
DIRECT_DOWNLOAD_FILENAME = "download.media"
DEFAULT_ONLINE_NAME = "online-media"
HTTP_USER_AGENT = f"VideoTranscriber/{__version__}"
JAVASCRIPT_RUNTIMES = ("deno", "node")
DEFAULT_PLATFORM_CACHE = False
DEFAULT_WORK_PREFIX = "transcribe-"
