import argparse
from pathlib import Path

from transcriber.cli.validation import (
    model_revision,
    nonnegative_int,
    nonnegative_number,
    positive_number,
)
from transcriber.exporting.constants import DEFAULT_FORMATS, DEFAULT_OUTPUT_DIRECTORY
from transcriber.feedback.constants import DEFAULT_PROGRESS_MODE, PROGRESS_MODES
from transcriber.ingestion.constants import (
    DEFAULT_DOWNLOAD_DEADLINE_SECONDS,
    DEFAULT_MAX_DURATION_SECONDS,
    DEFAULT_MAX_INPUT_MIB,
)
from transcriber.transcription.constants import (
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_CPU_THREADS,
    DEFAULT_DEVICE,
    DEFAULT_MODEL,
    DEFAULT_MODEL_CACHE,
    DEFAULT_WINDOW_SECONDS,
    MIN_WINDOW_SECONDS,
    SUPPORTED_DEVICES,
)


def add_output_arguments(parser: argparse.ArgumentParser):
    group = parser.add_argument_group("transcript output")
    group.add_argument("-o", "--output-dir", type=Path, default=DEFAULT_OUTPUT_DIRECTORY)
    group.add_argument("--name", help="Optional label added to the timestamped source filename")
    group.add_argument(
        "--formats", default=DEFAULT_FORMATS, help="Comma-separated: txt,json,srt,vtt"
    )
    group.add_argument(
        "--overwrite", action="store_true", help="Replace existing transcript outputs"
    )


def add_model_arguments(parser: argparse.ArgumentParser):
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Whisper model name or path")
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_CACHE)
    parser.add_argument(
        "--model-revision", type=model_revision, help="Exact Hugging Face commit for Whisper"
    )


def add_recognition_arguments(parser: argparse.ArgumentParser):
    group = parser.add_argument_group("local speech recognition")
    add_model_arguments(group)
    group.add_argument("--language", help="Language code (e.g. en, sw); default: auto-detect")
    group.add_argument("--device", choices=SUPPORTED_DEVICES, default=DEFAULT_DEVICE)
    group.add_argument(
        "--compute-type", default=DEFAULT_COMPUTE_TYPE, help="default, int8, float32, float16, …"
    )
    group.add_argument("--cpu-threads", type=nonnegative_int, default=DEFAULT_CPU_THREADS)
    group.add_argument("--no-vad", action="store_true", help="Disable speech activity filtering")
    group.add_argument(
        "--song-silence-guard",
        action="store_true",
        help="Reduce invented lyrics near pauses in Song mode",
    )
    group.add_argument("--song", action="store_true", help="Transcribe singing over music")
    group.add_argument(
        "--detect-vocals",
        action="store_true",
        help="Use the installed offline separator to find song vocal sections",
    )
    group.add_argument("--hotwords", help="Short vocabulary hints repeated throughout recognition")
    group.add_argument("--initial-prompt", help="Optional vocabulary/context in the audio language")
    group.add_argument(
        "--window-seconds",
        type=nonnegative_int,
        default=DEFAULT_WINDOW_SECONDS,
        help=f"Audio seconds per inference window ({MIN_WINDOW_SECONDS}–{DEFAULT_WINDOW_SECONDS})",
    )
    group.add_argument(
        "--start-seconds", type=nonnegative_number, help="Start inference at this playback time"
    )
    group.add_argument(
        "--end-seconds", type=positive_number, help="Stop inference at this playback time"
    )
    group.add_argument("--align", action="store_true", help="Refine English word timings locally")
    group.add_argument(
        "--align-text",
        type=Path,
        metavar="FILE",
        help="Align supplied English lyrics or transcript lines instead of recognising words",
    )
    group.add_argument(
        "--alignment-anchors",
        type=Path,
        metavar="FILE",
        help="JSON start anchors for groups of supplied lyric or transcript lines",
    )
    group.add_argument(
        "--mixed-language",
        action="store_true",
        help="Enable experimental language redetection for multilingual audio",
    )
    mode = group.add_mutually_exclusive_group()
    mode.add_argument(
        "--audio-only", action="store_true", help="Transcribe audio locally (default)"
    )
    mode.add_argument(
        "--youtube-captions",
        action="store_true",
        help="Download existing YouTube captions without transcribing audio",
    )


def add_input_arguments(parser: argparse.ArgumentParser):
    group = parser.add_argument_group("input and resource limits")
    group.add_argument(
        "--audio-stream",
        type=nonnegative_int,
        default=0,
        help="Zero-based audio-track index; default: first track",
    )
    group.add_argument("--reduce-rumble", action="store_true", help="Reduce low-frequency rumble")
    group.add_argument(
        "--direct-url", action="store_true", help="Fetch an extensionless URL as media"
    )
    group.add_argument(
        "--max-duration",
        type=positive_number,
        default=DEFAULT_MAX_DURATION_SECONDS,
        help="Maximum media duration in seconds",
    )
    group.add_argument(
        "--max-download-mb",
        type=positive_number,
        default=DEFAULT_MAX_INPUT_MIB,
        help="Maximum input size in MiB",
    )
    group.add_argument(
        "--download-timeout",
        type=positive_number,
        default=DEFAULT_DOWNLOAD_DEADLINE_SECONDS,
        help="Direct-download deadline in seconds (platform extractor has per-request timeouts)",
    )
    group.add_argument(
        "--allow-private-network",
        action="store_true",
        help="Allow trusted local-network direct media URLs",
    )
    group.add_argument("--work-dir", type=Path, help="Parent for temporary media; removed on exit")


def add_feedback_arguments(parser: argparse.ArgumentParser):
    group = parser.add_argument_group("progress and diagnostics")
    group.add_argument(
        "--progress",
        choices=PROGRESS_MODES,
        default=DEFAULT_PROGRESS_MODE,
        help="auto: live terminal or plain logs; json: newline-delimited events on stderr",
    )
    group.add_argument(
        "--quiet", action="store_true", help="Hide routine progress; keep warnings/errors"
    )
    group.add_argument("--error-format", choices=("text", "json"), default="text")
