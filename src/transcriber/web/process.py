import json
import os
import signal
import subprocess
from contextlib import suppress
from pathlib import Path

from transcriber.credentials import child_environment
from transcriber.web.constants import RESULT_FILENAME


def cancel_process(process: subprocess.Popen, force: bool = False):
    with suppress(ProcessLookupError):
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL if force else signal.SIGINT)
        elif force:
            process.kill()
        else:
            process.send_signal(signal.CTRL_BREAK_EVENT)


def capture_result(job, command: list[str], base: Path) -> tuple[int, dict | None]:
    group = (
        {"start_new_session": True}
        if os.name == "posix"
        else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    )
    try:
        with subprocess.Popen(
            command,
            cwd=base,
            env=child_environment(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            **group,
        ) as child:
            with job.lock:
                job.process = child
                if job.state == "cancelling":
                    cancel_process(child)
            for line in child.stderr:
                job.read_event(line)
            status = child.wait()
        result = job.directory / RESULT_FILENAME
        return status, json.loads(result.read_text(encoding="utf-8")) if status == 0 else None
    except (OSError, ValueError):
        return 1, None
