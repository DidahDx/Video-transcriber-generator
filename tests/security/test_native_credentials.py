"""Contract tests for platform adapters without accessing a user's native store."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from transcriber.providers import native

SERVICE = "synthetic-service"
VALUE = b"synthetic-value"


def adapter(name):
    path = Path(native.__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_windows_credentials_use_user_local_scope_and_wide_text(monkeypatch):
    class Missing(Exception):
        winerror = 1168

    store = {}

    def read(name, kind):
        if name not in store:
            raise Missing
        return {"CredentialBlob": store[name]}

    def write(data, flags):
        assert data["Persist"] == 2
        store[data["TargetName"]] = data["CredentialBlob"].encode("utf-16-le")

    win = SimpleNamespace(
        CRED_TYPE_GENERIC=1,
        CRED_PERSIST_LOCAL_MACHINE=2,
        CredRead=read,
        CredWrite=write,
        CredDelete=lambda name, kind: store.pop(name),
    )
    monkeypatch.setitem(sys.modules, "win32cred", win)
    monkeypatch.setitem(sys.modules, "winerror", SimpleNamespace(ERROR_NOT_FOUND=1168))
    monkeypatch.setitem(sys.modules, "pywintypes", SimpleNamespace(error=Missing))
    windows = adapter("windows")
    assert not windows.exists(SERVICE)
    windows.write(SERVICE, VALUE, False)
    assert windows.read(SERVICE) == VALUE
    windows.write(SERVICE, b"new", True)
    assert windows.read(SERVICE) == b"new"
    assert len(store) == 1
    windows.remove(SERVICE)
    assert not windows.exists(SERVICE)


@pytest.mark.parametrize("locked,count", [(True, 0), (False, 2)])
def test_linux_refuses_locked_or_duplicate_entries(monkeypatch, locked, count):
    api = Mock()
    collection = api.Collection.return_value
    collection.is_locked.return_value = locked
    collection.search_items.return_value = [Mock() for _ in range(count)]
    monkeypatch.setitem(sys.modules, "secretstorage", api)
    linux = adapter("linux")
    with pytest.raises(RuntimeError):
        linux.write(SERVICE, VALUE, False)
    collection.create_item.assert_not_called()
    api.dbus_init.return_value.close.assert_called_once()


def test_linux_updates_without_deleting_and_closes_connection(monkeypatch):
    api = Mock()
    collection = api.Collection.return_value
    item = Mock()
    collection.is_locked.return_value = False
    item.is_locked.return_value = False
    collection.search_items.return_value = [item]
    monkeypatch.setitem(sys.modules, "secretstorage", api)
    linux = adapter("linux")
    linux.write(SERVICE, VALUE, True)
    item.set_secret.assert_called_once_with(VALUE)
    item.delete.assert_not_called()
    api.dbus_init.return_value.close.assert_called_once()


def test_unsupported_platform_fails_closed(monkeypatch):
    monkeypatch.setattr(sys, "platform", "unsupported")
    with pytest.raises(RuntimeError):
        native.backend()
