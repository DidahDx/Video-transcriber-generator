from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest

from transcriber.web import startup


@pytest.mark.parametrize(
    ("local_ok", "interactive", "answer", "expected_commands"),
    [
        (True, True, None, ["offline-sync", "serve"]),
        (False, False, None, ["offline-sync"]),
        (False, True, "", ["offline-sync"]),
        (False, True, "n", ["offline-sync"]),
        (False, True, "yes", ["offline-sync", "online-sync", "serve"]),
    ],
)
def test_setup_requests_consent_before_online_sync(
    monkeypatch, tmp_path, local_ok, interactive, answer, expected_commands
):
    executed = []

    def run(command, **kwargs):
        if command[1] == "run":
            executed.append("serve")
            assert kwargs["cwd"] == tmp_path
            assert {"--offline", "--no-sync", "--no-python-downloads"} <= set(command)
            assert command[-4:] == ["-m", "transcriber.web", "--port", "8766"]
            return CompletedProcess(command, 0)
        offline = "--offline" in command
        if offline:
            assert "--no-python-downloads" in command
        executed.append("offline-sync" if offline else "online-sync")
        return CompletedProcess(command, int(offline and not local_ok), stderr="")

    stdin = Mock()
    stdin.isatty.return_value = interactive
    prompt = Mock(return_value=answer)
    monkeypatch.setattr(startup.sys, "stdin", stdin)
    monkeypatch.setattr("builtins.input", prompt)
    monkeypatch.setattr(startup.subprocess, "run", run)

    result = startup.start_website("uv", tmp_path, "3.12", ["--port", "8766"])

    assert executed == expected_commands
    assert result == (0 if "serve" in expected_commands else startup.SETUP_FAILED)
    assert prompt.call_count == int(not local_ok and interactive)


def test_setup_only_prepares_environment_without_starting_server(monkeypatch, tmp_path, capsys):
    run = Mock(return_value=CompletedProcess([], 0))
    monkeypatch.setattr(startup.subprocess, "run", run)

    result = startup.start_website("uv", tmp_path, "3.12", ["--setup-only"])

    assert result == 0
    assert run.call_count == 1
    assert run.call_args.args[0][1] == "sync"
    assert "--offline" in run.call_args.args[0]
    assert "Setup complete" in capsys.readouterr().out
