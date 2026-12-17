"""Prepare the website's locked environment with explicit download consent."""

import subprocess
import sys
from pathlib import Path

from transcriber.credentials import child_environment

SETUP_FAILED = 1
CANCELLED = 130
SETUP_ONLY = "--setup-only"


def approve_dependency_download() -> bool:
    if not sys.stdin.isatty():
        return False
    print(
        "Setup needs to fetch files. This can download Python and the app's "
        "locked packages. Speech models are handled separately in the website.",
        file=sys.stderr,
    )
    try:
        return input("Allow these setup downloads? [y/N] ").strip().lower() in {"y", "yes"}
    except EOFError:
        return False


def prepare_environment(uv: str, project: Path, version: str) -> bool:
    sync = [
        uv,
        "sync",
        "--project",
        str(project),
        "--locked",
        "--no-dev",
        "--inexact",
        "--python",
        version,
    ]
    offline = subprocess.run(
        [*sync, "--offline", "--no-python-downloads"],
        check=False,
        env=child_environment(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if offline.returncode == 0:
        return True
    if not approve_dependency_download():
        print(
            "Setup stopped. No setup downloads were approved. "
            "Run the launcher in a terminal to try again.",
            file=sys.stderr,
        )
        if offline.stderr:
            print(offline.stderr.rstrip(), file=sys.stderr)
        return False
    return subprocess.run(sync, check=False, env=child_environment()).returncode == 0


def start_website(uv: str, project: Path, version: str, arguments: list[str]) -> int:
    if SETUP_ONLY in arguments and arguments != [SETUP_ONLY]:
        print("Run --setup-only by itself. Add website options when launching.", file=sys.stderr)
        return SETUP_FAILED
    try:
        if not prepare_environment(uv, project, version):
            return SETUP_FAILED
        if arguments == [SETUP_ONLY]:
            print(
                "Setup complete. Run the launcher again without --setup-only to open the website."
            )
            return 0
        return subprocess.run(
            [
                uv,
                "run",
                "--project",
                str(project),
                "--python",
                version,
                "--offline",
                "--no-sync",
                "--no-python-downloads",
                "--",
                "python",
                "-m",
                "transcriber.web",
                *arguments,
            ],
            cwd=project,
            env=child_environment(),
            check=False,
        ).returncode
    except KeyboardInterrupt:
        return CANCELLED
    except OSError:
        print("Could not start setup. Check that uv --version works.", file=sys.stderr)
        return SETUP_FAILED
