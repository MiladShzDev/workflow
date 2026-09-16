from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys
from dataclasses import dataclass
from typing import Protocol

from agent.providers.secrets import SecretStore


_SERVICE = "com.myagent.provider"
_PREFIX = "myagent:provider:"


class NativeSecretStoreError(RuntimeError):
    """Raised when an OS-native credential operation cannot be completed."""


class _NativeGateway(Protocol):
    def get(self, reference: str) -> str | None: ...
    def set(self, reference: str, value: str) -> None: ...
    def delete(self, reference: str) -> bool: ...
    def references(self) -> tuple[str, ...]: ...


def _validate(reference: str) -> str:
    if not isinstance(reference, str) or not reference.strip():
        raise ValueError("Secret reference is required")
    return reference


def _validate_value(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Secret value must be a string")
    return value


class NativeSecretStore:
    """SecretStore facade over an OS credential backend.

    The gateway is deliberately injectable so CI never needs real credentials.
    Production construction selects the native backend for the running OS.
    """

    def __init__(self, gateway: _NativeGateway) -> None:
        self._gateway = gateway

    def get(self, reference: str) -> str | None:
        return self._gateway.get(_validate(reference))

    def set(self, reference: str, value: str) -> None:
        self._gateway.set(_validate(reference), _validate_value(value))

    def delete(self, reference: str) -> bool:
        return self._gateway.delete(_validate(reference))

    def has(self, reference: str) -> bool:
        return self.get(reference) is not None

    def references(self) -> tuple[str, ...]:
        return tuple(self._gateway.references())


@dataclass(frozen=True, slots=True)
class PlatformSecretStoreConfig:
    service: str = _SERVICE
    target_prefix: str = _PREFIX


class _MacOSKeychainGateway:
    def __init__(self, config: PlatformSecretStoreConfig) -> None:
        if sys.platform != "darwin":
            raise NativeSecretStoreError("macOS Keychain is unavailable on this platform")
        library = ctypes.util.find_library("Security")
        if not library:
            raise NativeSecretStoreError("macOS Security framework is unavailable")
        self._security = ctypes.CDLL(library)
        self._config = config
        self._configure()

    def _configure(self) -> None:
        security = self._security
        security.SecKeychainFindGenericPassword.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_uint32),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        security.SecKeychainFindGenericPassword.restype = ctypes.c_int32
        security.SecKeychainAddGenericPassword.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        security.SecKeychainAddGenericPassword.restype = ctypes.c_int32
        security.SecKeychainItemModifyAttributesAndData.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
        ]
        security.SecKeychainItemModifyAttributesAndData.restype = ctypes.c_int32
        security.SecKeychainItemDelete.argtypes = [ctypes.c_void_p]
        security.SecKeychainItemDelete.restype = ctypes.c_int32
        security.SecKeychainItemFreeContent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        security.SecKeychainItemFreeContent.restype = ctypes.c_int32

    @staticmethod
    def _bytes(value: str) -> bytes:
        return value.encode("utf-8")

    def _find(self, reference: str) -> tuple[ctypes.c_void_p | None, bytes | None]:
        service = self._bytes(self._config.service)
        account = self._bytes(reference)
        length = ctypes.c_uint32(0)
        data = ctypes.c_void_p()
        item = ctypes.c_void_p()
        status = self._security.SecKeychainFindGenericPassword(
            None,
            len(service),
            ctypes.c_char_p(service),
            len(account),
            ctypes.c_char_p(account),
            ctypes.byref(length),
            ctypes.byref(data),
            ctypes.byref(item),
        )
        if status == 44:  # errSecItemNotFound
            return None, None
        if status != 0:
            raise NativeSecretStoreError(f"Keychain lookup failed: {status}")
        try:
            return item, ctypes.string_at(data, length.value)
        finally:
            self._security.SecKeychainItemFreeContent(None, data)

    def get(self, reference: str) -> str | None:
        item, value = self._find(reference)
        del item
        return None if value is None else value.decode("utf-8")

    def set(self, reference: str, value: str) -> None:
        service = self._bytes(self._config.service)
        account = self._bytes(reference)
        secret = self._bytes(value)
        item, _ = self._find(reference)
        if item is not None:
            status = self._security.SecKeychainItemModifyAttributesAndData(
                item, None, len(secret), ctypes.c_char_p(secret)
            )
            if status != 0:
                raise NativeSecretStoreError(f"Keychain update failed: {status}")
            return
        created = ctypes.c_void_p()
        status = self._security.SecKeychainAddGenericPassword(
            None,
            len(service),
            ctypes.c_char_p(service),
            len(account),
            ctypes.c_char_p(account),
            len(secret),
            ctypes.c_char_p(secret),
            ctypes.byref(created),
        )
        if status != 0:
            raise NativeSecretStoreError(f"Keychain write failed: {status}")

    def delete(self, reference: str) -> bool:
        item, _ = self._find(reference)
        if item is None:
            return False
        status = self._security.SecKeychainItemDelete(item)
        if status == 44:
            return False
        if status != 0:
            raise NativeSecretStoreError(f"Keychain delete failed: {status}")
        return True

    def references(self) -> tuple[str, ...]:
        # Keychain enumeration requires a separate search API and can expose
        # account metadata. The production boundary intentionally does not
        # provide a metadata index until that API is implemented and tested.
        return ()


class _WindowsCredentialGateway:
    """Windows Credential Manager gateway.

    This class is constructed only on Windows. Native structures are kept
    private so credential values never become part of provider metadata APIs.
    """

    CRED_TYPE_GENERIC = 1
    ERROR_NOT_FOUND = 1168

    class _Credential(ctypes.Structure):
        _fields_ = [
            ("Flags", ctypes.c_uint32),
            ("Type", ctypes.c_uint32),
            ("TargetName", ctypes.c_wchar_p),
            ("Comment", ctypes.c_wchar_p),
            ("LastWritten", ctypes.c_byte * 8),
            ("CredentialBlobSize", ctypes.c_uint32),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", ctypes.c_uint32),
            ("AttributeCount", ctypes.c_uint32),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", ctypes.c_wchar_p),
            ("UserName", ctypes.c_wchar_p),
        ]

    def __init__(self, config: PlatformSecretStoreConfig) -> None:
        if os.name != "nt":
            raise NativeSecretStoreError("Windows Credential Manager is unavailable on this platform")
        self._advapi32 = ctypes.WinDLL("Advapi32.dll")
        self._kernel32 = ctypes.WinDLL("Kernel32.dll")
        self._config = config
        self._configure()

    def _configure(self) -> None:
        self._advapi32.CredReadW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.POINTER(ctypes.POINTER(self._Credential))
        ]
        self._advapi32.CredReadW.restype = ctypes.c_bool
        self._advapi32.CredWriteW.argtypes = [
            ctypes.POINTER(self._Credential), ctypes.c_uint32
        ]
        self._advapi32.CredWriteW.restype = ctypes.c_bool
        self._advapi32.CredDeleteW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
        self._advapi32.CredDeleteW.restype = ctypes.c_bool
        self._advapi32.CredFree.argtypes = [ctypes.c_void_p]
        self._advapi32.CredFree.restype = None
        self._kernel32.GetLastError.restype = ctypes.c_uint32

    def _target(self, reference: str) -> str:
        return self._config.target_prefix + reference

    def get(self, reference: str) -> str | None:
        credential = ctypes.POINTER(self._Credential)()
        if not self._advapi32.CredReadW(self._target(reference), self.CRED_TYPE_GENERIC, 0, ctypes.byref(credential)):
            if self._kernel32.GetLastError() == self.ERROR_NOT_FOUND:
                return None
            raise NativeSecretStoreError("Credential Manager lookup failed")
        try:
            raw = ctypes.string_at(credential.contents.CredentialBlob, credential.contents.CredentialBlobSize)
            return raw.decode("utf-16-le")
        finally:
            self._advapi32.CredFree(credential)

    def set(self, reference: str, value: str) -> None:
        target = self._target(reference)
        blob = value.encode("utf-16-le")
        blob_buffer = (ctypes.c_byte * len(blob)).from_buffer_copy(blob)
        credential = self._Credential()
        credential.Type = self.CRED_TYPE_GENERIC
        credential.TargetName = target
        credential.CredentialBlobSize = len(blob)
        credential.CredentialBlob = ctypes.cast(blob_buffer, ctypes.POINTER(ctypes.c_byte))
        credential.Persist = 2  # CRED_PERSIST_LOCAL_MACHINE
        if not self._advapi32.CredWriteW(ctypes.byref(credential), 0):
            raise NativeSecretStoreError("Credential Manager write failed")

    def delete(self, reference: str) -> bool:
        if self._advapi32.CredDeleteW(self._target(reference), self.CRED_TYPE_GENERIC, 0):
            return True
        if self._kernel32.GetLastError() == self.ERROR_NOT_FOUND:
            return False
        raise NativeSecretStoreError("Credential Manager delete failed")

    def references(self) -> tuple[str, ...]:
        return ()


def create_platform_secret_store(
    config: PlatformSecretStoreConfig | None = None,
) -> SecretStore:
    """Create the production OS-native SecretStore; never falls back to plaintext."""
    config = config or PlatformSecretStoreConfig()
    if sys.platform == "darwin":
        return NativeSecretStore(_MacOSKeychainGateway(config))
    if os.name == "nt":
        return NativeSecretStore(_WindowsCredentialGateway(config))
    raise NativeSecretStoreError("No supported OS-native secret store is available")
