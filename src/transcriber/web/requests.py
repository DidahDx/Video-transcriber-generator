import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from transcriber.cli.parser import build_parser
from transcriber.exporting.constants import DEFAULT_OUTPUT_DIRECTORY
from transcriber.ingestion.locations import parse_remote_url
from transcriber.ingestion.platform_links import clean_platform_link
from transcriber.transcription.constants import DEFAULT_MODEL_CACHE
from transcriber.web.constants import DEFAULT_WEB_WORK_ROOT, OPERATIONS

OUTPUT_FLAGS = ("formats", "name", "output_dir", "overwrite")
FLAG_SWITCHES = frozenset(
    {
        "overwrite",
        "no_vad",
        "song",
        "song_silence_guard",
        "detect_vocals",
        "reduce_rumble",
        "align",
        "mixed_language",
        "audio_only",
        "youtube_captions",
        "direct_url",
        "allow_private_network",
    }
)
PRESENTATION_KEYS = frozenset({"progress", "quiet", "error_format"})
MODEL_DOWNLOAD_KEYS = frozenset({"model", "model_dir", "model_revision"})
DIRECTORY_ROOTS = {
    "model_dir": DEFAULT_MODEL_CACHE,
    "output_dir": DEFAULT_OUTPUT_DIRECTORY,
    "work_dir": DEFAULT_WEB_WORK_ROOT,
}
HUB_MODEL = re.compile(r"[\w.-]+/[\w.-]+", re.ASCII)
PATH_SELECTORS = frozenset({"model_dir", "output_dir", "work_dir"})
SOURCE_MODES = frozenset({"file", "link", "path"})


class RequestInvalid(ValueError):
    pass


def flag_values() -> dict:
    result = {}
    for action in build_parser()._actions:
        if action.option_strings and action.dest not in {"help", "version"}:
            result[action.dest] = (
                str(action.default) if isinstance(action.default, Path) else action.default
            )
    return result


@dataclass
class JobRequest:
    operation: str
    mode: str
    source: str
    options: dict = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict):
        operation = payload.get("operation")
        mode = payload.get("mode", "file")
        source = payload.get("source", "")
        options = payload.get("options", {})
        if operation not in OPERATIONS or mode not in SOURCE_MODES:
            raise RequestInvalid("Select a supported task and source type.")
        if not isinstance(source, str) or not isinstance(options, dict):
            raise RequestInvalid("The job settings are invalid.")
        allowed = set(flag_values()) - {"align_text", "alignment_anchors"}
        if operation == "download-model":
            allowed = MODEL_DOWNLOAD_KEYS
        elif operation != "transcribe":
            allowed = set(OUTPUT_FLAGS) | PRESENTATION_KEYS
        if set(options) - allowed:
            raise RequestInvalid("One or more settings are unavailable for this task.")
        if options.get("progress", "auto") not in ("auto", "plain", "json", "none"):
            raise RequestInvalid("Select a supported progress display.")
        if options.get("error_format", "text") not in ("text", "json"):
            raise RequestInvalid("Select a supported diagnostic format.")
        request = cls(operation, mode, source.strip(), options)
        if operation == "transcribe" and mode == "link":
            if options.get("direct_url"):
                parse_remote_url(request.source)
            else:
                request.source = clean_platform_link(request.source)
        return request


def approved_path(value: str, root: Path) -> Path:
    root = root.resolve()
    path = Path(value).expanduser()
    path = (root / path if not path.is_absolute() else path).resolve()
    if not path.is_relative_to(root):
        raise RequestInvalid(f"Choose a path within the configured {root.name} folder.")
    return path


def select_media(value: str, root: Path) -> Path:
    if value.lower().startswith("file:"):
        parsed = urlsplit(value)
        if parsed.netloc not in ("", "localhost") or parsed.query or parsed.fragment:
            raise RequestInvalid("Choose a file URL on this computer.")
        value = unquote(parsed.path)
    path = approved_path(value, root)
    if not value or not path.is_file():
        raise RequestInvalid("Select an existing file within the approved media folder.")
    return path


def option_arguments(options: dict, base: Path, allow_private: bool) -> list[str]:
    arguments = []
    for key, value in options.items():
        if value is None or value == "" or key in PRESENTATION_KEYS:
            continue
        flag = "--" + key.replace("_", "-")
        if key in FLAG_SWITCHES:
            if type(value) is not bool:
                raise RequestInvalid("A toggle value is invalid.")
            if value:
                if key == "allow_private_network" and not allow_private:
                    raise RequestInvalid("Private links require the local launcher opt-in.")
                arguments.append(flag)
            continue
        if type(value) not in (str, int, float):
            raise RequestInvalid("A setting has an invalid value.")
        if key in PATH_SELECTORS:
            value = approved_path(str(value), base / DIRECTORY_ROOTS[key])
        if key == "model" and (str(value).startswith((".", "/", "~")) or "/" in str(value)):
            local = base / DEFAULT_MODEL_CACHE / str(value)
            if local.is_dir() or not HUB_MODEL.fullmatch(str(value)):
                value = approved_path(str(value), base / DEFAULT_MODEL_CACHE)
        arguments.append(f"{flag}={value}")
    return arguments


class WorkerParser(argparse.ArgumentParser):
    def error(self, message):
        raise RequestInvalid(message)
