import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp
from urllib.parse import urlsplit
from urllib.request import url2pathname

from tests.reference_audio.metrics import edit_distance
from tests.reference_audio.references import normalized_tokens
from transcriber.errors import TranscriptionError
from transcriber.exporting.constants import MANIFEST_EXTENSION
from transcriber.exporting.verify import verify_bundle
from transcriber.ingestion.constants import LOCAL_FILE_HOSTS
from transcriber.ingestion.locations import parse_remote_url
from transcriber.transcription.constants import DEFAULT_MODEL, DEFAULT_MODEL_CACHE

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = PROJECT / "tests" / "fixtures" / "offline-songs" / "cases.json"
RESULTS_DIRECTORY = "results"
REPORT_NAME = "report.json"
LOG_NAME = "run.log"
VARIANTS = {"song": (), "detect-vocals": ("--detect-vocals",)}


@dataclass(frozen=True)
class SongCase:
    audio: Path
    expected: list[str]
    language: str | None
    url: str | None


def local_fixture(root: Path, name: object, field: str) -> Path:
    if not isinstance(name, str) or not name:
        raise ValueError(f"{field} must be a relative local file path.")
    if field == "audio" and name.startswith("file:"):
        parsed = urlsplit(name)
        path = Path(url2pathname(parsed.path))
        if (
            parsed.netloc not in LOCAL_FILE_HOSTS
            or parsed.query
            or parsed.fragment
            or not path.is_absolute()
        ):
            raise ValueError("Use a local file URL with an absolute path.")
    else:
        path = Path(name)
        if path.is_absolute() or "://" in name:
            raise ValueError(f"{field} must be a relative local file path.")
    path = (root / path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"{field} must be a file inside the manifest folder.")
    return path


def song_source(entry: dict, root: Path) -> tuple[Path, str | None]:
    audio = entry.get("audio")
    url = entry.get("url")
    if url is None:
        return local_fixture(root, audio, "audio"), None
    if not isinstance(url, str):
        raise ValueError("url must be an HTTP(S) link or a local file URL.")
    if url.startswith("file:"):
        if audio is not None:
            raise ValueError("Choose one local audio source.")
        return local_fixture(root, url, "audio"), None
    parse_remote_url(url)
    if audio is None:
        raise ValueError("Save a local copy and set audio. Online links are kept for reference.")
    return local_fixture(root, audio, "audio"), url


def read_case(entry: object, root: Path) -> SongCase:
    if not isinstance(entry, dict):
        raise ValueError("Each case must be a JSON object.")
    audio, url = song_source(entry, root)
    lyrics = local_fixture(root, entry.get("lyrics"), "lyrics")
    expected = normalized_tokens(lyrics.read_text(encoding="utf-8"))
    if not expected:
        raise ValueError("The lyrics file needs at least one word.")
    language = entry.get("language")
    if language is not None and (not isinstance(language, str) or not language.strip()):
        raise ValueError("The optional language must be a language code.")
    return SongCase(audio, expected, language, url)


def run_variant(case: SongCase, options, directory: Path, flags: tuple[str, ...]) -> dict:
    directory.mkdir(parents=True)
    command = [
        sys.executable,
        "-m",
        "transcriber",
        str(case.audio),
        "--song",
        "--model",
        options.model,
        "--model-dir",
        str(options.model_dir.resolve()),
        "--formats",
        "json",
        "--output-dir",
        str(directory),
        "--progress",
        "plain",
        *flags,
    ]
    if case.language:
        command.extend(("--language", case.language))
    if options.model_revision:
        command.extend(("--model-revision", options.model_revision))
    with (directory / LOG_NAME).open("w", encoding="utf-8") as log:
        process = subprocess.run(
            command,
            cwd=PROJECT,
            env={**os.environ, "HF_HUB_OFFLINE": "1"},
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if process.returncode:
        raise ValueError(f"Transcription exited with code {process.returncode}. See {LOG_NAME}.")
    manifests = list(directory.glob(f"*.{MANIFEST_EXTENSION}"))
    if len(manifests) != 1:
        raise ValueError("Expected one completion manifest.")
    verify_bundle(manifests[0], ["json"])
    transcript = json.loads(manifests[0].with_suffix(".json").read_text(encoding="utf-8"))
    predicted = normalized_tokens(transcript["text"])
    if not predicted:
        raise ValueError("The recognizer returned no words.")
    vocal_detection = transcript["engine"].get("vocal_detection")
    if flags and not vocal_detection:
        raise ValueError("Expected vocal detection metadata in the transcript.")
    return {
        "status": "ok",
        "word_error_rate": edit_distance(case.expected, predicted) / len(case.expected),
        "reference_words": len(case.expected),
        "recognized_words": len(predicted),
        "model_provenance": transcript["engine"]["model_provenance"],
        "vocal_detection": vocal_detection,
        "transcript": manifests[0].with_suffix(".json").name,
    }


def evaluate_case(entry: object, options, run: Path, index: int) -> dict:
    try:
        case = read_case(entry, options.manifest.parent)
    except (OSError, ValueError, TranscriptionError) as error:
        print(f"Case {index}: {error}", file=sys.stderr)
        return {"case": index, "status": "failed", "error": str(error)}

    print(f"Case {index}: {case.audio.name}", flush=True)
    variants = {}
    for name, flags in VARIANTS.items():
        directory = run / f"case-{index}" / name
        try:
            result = run_variant(case, options, directory, flags)
            print(f"  {name}: {result['word_error_rate']:.1%} word error rate", flush=True)
        except (OSError, ValueError, TranscriptionError) as error:
            result = {"status": "failed", "error": str(error)}
            print(f"  {name}: {error}", file=sys.stderr)
        variants[name] = result
    status = "ok" if all(result["status"] == "ok" for result in variants.values()) else "failed"
    result = {"case": index, "audio": case.audio.name, "status": status, "variants": variants}
    if case.url:
        result["url"] = case.url
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare song transcription on private local files."
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--model-dir", type=Path, default=PROJECT / DEFAULT_MODEL_CACHE)
    parser.add_argument("--model-revision")
    options = parser.parse_args(argv)
    options.manifest = DEFAULT_MANIFEST.resolve()
    try:
        entries = json.loads(options.manifest.read_text(encoding="utf-8"))
    except FileNotFoundError:
        entries = []
    except (OSError, ValueError) as error:
        parser.error(f"Could not read the cases file. {error}")
    if not isinstance(entries, list):
        parser.error("Expected a JSON array of cases.")
    if not entries:
        print(f"No offline song cases found in {options.manifest}.")
        return 0

    results = options.manifest.parent / RESULTS_DIRECTORY
    results.mkdir(exist_ok=True)
    run = Path(mkdtemp(prefix="run-", dir=results))
    cases = [evaluate_case(entry, options, run, index) for index, entry in enumerate(entries, 1)]
    report = run / REPORT_NAME
    report.write_text(json.dumps({"cases": cases}, indent=2) + "\n", encoding="utf-8")
    print(f"Report saved to {report}")
    return int(any(case["status"] != "ok" for case in cases))


if __name__ == "__main__":
    raise SystemExit(main())
