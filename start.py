"""Set up the locked environment and run the transcription CLI."""

import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_DIRECTORY = PROJECT_ROOT / "src"
PYTHON_VERSION = "3.12"
UV_EXE = "uv"
UV_INSTALL_URL = "https://docs.astral.sh/uv/getting-started/installation/"
CLI_EXE = "transcribe"
INFO_FLAGS = ("-h", "--help", "--version")
STARTUP_FAILED = 1
CANCELLED = 130


def show_cli_info(arguments: list[str]) -> None:
    sys.path.insert(0, str(SOURCE_DIRECTORY))
    from transcriber.cli.parser import parse_arguments

    parse_arguments(arguments or ["--help"])


def run_transcription(arguments: list[str]) -> int:
    uv = shutil.which(UV_EXE)
    if uv is None:
        print(
            "Error [UV_MISSING]: uv is required to set up the transcription environment.\n"
            f"Next: Install uv and reopen your terminal. {UV_INSTALL_URL}",
            file=sys.stderr,
        )
        return STARTUP_FAILED

    sys.path.insert(0, str(SOURCE_DIRECTORY))
    from transcriber.credentials import child_environment

    if arguments[0] == "--web":
        from transcriber.web.startup import start_website

        return start_website(uv, PROJECT_ROOT, PYTHON_VERSION, arguments[1:])

    command = [
        uv,
        "run",
        "--locked",
        "--project",
        str(PROJECT_ROOT),
        "--python",
        PYTHON_VERSION,
        "--",
        CLI_EXE,
        *arguments,
    ]
    try:
        return subprocess.run(command, check=False, env=child_environment()).returncode
    except KeyboardInterrupt:
        return CANCELLED
    except OSError:
        print(
            "Error [STARTUP_FAILED]: The launcher could not start uv.\n"
            "Next: Check that uv runs with uv --version, then retry.",
            file=sys.stderr,
        )
        return STARTUP_FAILED


def main(arguments: list[str]) -> int:
    if not arguments or (len(arguments) == 1 and arguments[0] in INFO_FLAGS):
        show_cli_info(arguments)
        return 0
    return run_transcription(arguments)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
