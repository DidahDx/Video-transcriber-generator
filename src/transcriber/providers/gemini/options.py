from transcriber.providers.gemini.constants import PROVIDER
from transcriber.providers.gemini.response import LANGUAGE
from transcriber.providers.vault import DEFAULT_PROFILE, PROFILE

LOCAL = "local"
LOCAL_OPTIONS = (
    "song",
    "mixed_language",
    "model",
    "model_dir",
    "model_revision",
    "compute_type",
    "device",
    "cpu_threads",
    "window_seconds",
    "hotwords",
    "initial_prompt",
    "no_vad",
    "detect_vocals",
    "song_silence_guard",
    "align",
    "align_text",
    "alignment_anchors",
    "youtube_captions",
)


def add_provider_options(parser):
    parser.add_argument(
        "--provider",
        choices=(LOCAL, PROVIDER),
        default=LOCAL,
        help="Choose local recognition or a one-time approved Gemini upload",
    )
    parser.add_argument(
        "--profile", default=DEFAULT_PROFILE, help="Saved Gemini credential profile"
    )


def validate_provider(parser, args):
    if args.provider == LOCAL:
        if args.profile != DEFAULT_PROFILE:
            parser.error("--profile requires --provider gemini")
        return
    if not PROFILE.fullmatch(args.profile):
        parser.error("Choose a valid saved provider profile.")
    if args.language and not LANGUAGE.fullmatch(args.language):
        parser.error("Use a language code such as sw-KE or omit --language.")
    for name in LOCAL_OPTIONS:
        if getattr(args, name) != parser.get_default(name):
            parser.error(f"--{name.replace('_', '-')} is incompatible with Gemini transcription.")
