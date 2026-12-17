"""One local, user-scoped generic credential per provider profile."""

import pywintypes
import win32cred
import winerror

KIND = win32cred.CRED_TYPE_GENERIC


def read(service):
    try:
        blob = win32cred.CredRead(service, KIND)["CredentialBlob"]
        return blob.decode("utf-16-le").encode("ascii")
    except pywintypes.error as exc:
        if exc.winerror != winerror.ERROR_NOT_FOUND:
            raise
        return None


def exists(service):
    return read(service) is not None


def write(service, value, replace):
    if exists(service) != replace:
        raise RuntimeError("Credential state changed")
    win32cred.CredWrite(
        {
            "Type": KIND,
            "TargetName": service,
            "UserName": service,
            "CredentialBlob": value.decode("ascii"),
            "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
        },
        0,
    )


def remove(service):
    win32cred.CredDelete(service, KIND)
