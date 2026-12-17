import json
from unittest.mock import Mock

import pytest

from transcriber.cli import providers
from transcriber.errors import TranscriptionError
from transcriber.providers import vault

CANARY = "synthetic-canary"


@pytest.fixture
def storage(monkeypatch):
    keys = {}
    backend = Mock()
    backend.exists.side_effect = keys.__contains__
    backend.read.side_effect = keys.get
    backend.write.side_effect = lambda service, value, replace: keys.update({service: value})
    backend.remove.side_effect = keys.pop
    monkeypatch.setattr(vault.native, "backend", lambda: backend)
    return backend


def test_profiles_are_separate_and_never_return_key(storage):
    vault.save("gemini", "office", CANARY)
    assert vault.status("gemini", "office") == {"provider": "gemini", "saved": True}
    assert not vault.status("gemini")["saved"]
    assert not vault.status("groq", "office")["saved"]
    with pytest.raises(TranscriptionError) as error:
        vault.save("gemini", "office", "another")
    assert error.value.message == vault.EXISTS
    vault.save("gemini", "office", "another", replace=True)
    storage.remove.assert_not_called()
    vault.remove("gemini", "office")
    assert not vault.status("gemini", "office")["saved"]


@pytest.mark.parametrize("value", ["", " ", "bad\nvalue", "a" * (vault.MAX_BYTES + 1), "é"])
def test_invalid_keys_never_reach_backend(storage, value):
    with pytest.raises(TranscriptionError):
        vault.save("groq", "work", value)
    storage.write.assert_not_called()


def test_unavailable_backend_never_falls_back_or_leaks(storage, capsys):
    storage.exists.side_effect = RuntimeError(CANARY)
    assert providers.run(["status", "openai", "--json"]) == 1
    out, err = capsys.readouterr()
    assert CANARY not in out + err
    assert json.loads(err)["code"] == "VAULT_UNAVAILABLE"
    storage.write.assert_not_called()


def test_write_and_removal_must_be_verified(storage):
    storage.read.side_effect = lambda service: b"unexpected"
    with pytest.raises(TranscriptionError):
        vault.save("groq", "work", CANARY)
    storage.remove.side_effect = lambda service: None
    with pytest.raises(TranscriptionError):
        vault.remove("groq", "work")


@pytest.mark.parametrize("action", ["connect", "replace", "remove"])
def test_skill_cannot_modify_keys_or_echo_arguments(storage, action, capsys):
    with pytest.raises(SystemExit):
        providers.run([action, "openai", CANARY], status_only=True)
    assert CANARY not in capsys.readouterr().err
    storage.exists.assert_not_called()


def test_noninteractive_input_refused(storage, monkeypatch):
    monkeypatch.setattr(providers.sys.stdin, "isatty", lambda: False)
    assert providers.run(["connect", "groq"]) == 2
    storage.write.assert_not_called()


def test_private_terminal_flow(storage, monkeypatch, capsys):
    for stream in (providers.sys.stdin, providers.sys.stderr):
        monkeypatch.setattr(stream, "isatty", lambda: True)
    monkeypatch.setattr(providers.getpass, "getpass", lambda _: CANARY)
    assert providers.run(["connect", "groq"]) == 0
    monkeypatch.setattr("builtins.input", lambda: "n")
    assert providers.run(["remove", "groq"]) == 130
    assert providers.run(["status", "groq"], status_only=True) == 0
    out, err = capsys.readouterr()
    assert CANARY not in out + err
    assert json.loads(out.splitlines()[-1])["saved"]
    monkeypatch.setattr("builtins.input", lambda: "yes")
    assert providers.run(["remove", "groq"]) == 0
    assert not vault.status("groq")["saved"]


def test_echo_fallback_fails_closed(monkeypatch):
    import warnings

    def unsafe(prompt):
        warnings.warn("echo", providers.getpass.GetPassWarning, stacklevel=2)
        return CANARY

    monkeypatch.setattr(providers.getpass, "getpass", unsafe)
    with pytest.raises(TranscriptionError) as error:
        providers.private_input()
    assert error.value.message == providers.TERMINAL_REQUIRED
