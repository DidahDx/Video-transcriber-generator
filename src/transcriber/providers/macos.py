"""Generic passwords in the user's Keychain. Update in place to avoid delete-first loss."""

import Security as sec
from Foundation import NSData


def _query(service):
    return {
        sec.kSecClass: sec.kSecClassGenericPassword,
        sec.kSecAttrService: service,
        sec.kSecAttrAccount: service,
    }


def _check(status):
    if status != sec.errSecSuccess:
        raise RuntimeError("Keychain operation failed")


def exists(service):
    status, _ = sec.SecItemCopyMatching({**_query(service), sec.kSecReturnAttributes: True}, None)
    if status == sec.errSecItemNotFound:
        return False
    _check(status)
    return True


def read(service):
    status, data = sec.SecItemCopyMatching({**_query(service), sec.kSecReturnData: True}, None)
    _check(status)
    return bytes(data)


def write(service, value, replace):
    fields = {sec.kSecValueData: NSData.dataWithBytes_length_(value, len(value))}
    if replace:
        _check(sec.SecItemUpdate(_query(service), fields))
    else:
        status, _ = sec.SecItemAdd({**_query(service), **fields}, None)
        _check(status)


def remove(service):
    _check(sec.SecItemDelete(_query(service)))
