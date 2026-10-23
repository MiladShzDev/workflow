"""Release-controlled runtime manifest trust and durable replay checkpoint.

This module does not fetch or update trust roots. Trust-store changes are delivered
only through a reviewed application release. Replay state is local application
state and must be accessed through one coordinator instance per process.
"""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import stat
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
    VerifiedRuntimeManifest,
)

_KEY_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_BASE64URL_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")
_DIGEST_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate replay state key")
        result[key] = value
    return result


def _reject_nonfinite_number(value: str) -> None:
    raise ValueError("non-finite replay state number")


class RuntimeManifestTrustStoreError(ValueError):
    """Release trust-store data is malformed or cannot establish trust."""


class RuntimeManifestReplayStoreError(RuntimeError):
    """Durable anti-replay state is missing, corrupt, or cannot be safely stored."""


@dataclass(frozen=True, slots=True)
class RuntimeManifestTrustStore:
    """Validated immutable trust roots shipped by a reviewed application release."""

    trust_domain: str
    trusted_public_keys: Mapping[str, bytes]
    revoked_key_ids: frozenset[str]

    @classmethod
    def from_mapping(cls, document: Any) -> "RuntimeManifestTrustStore":
        if not isinstance(document, dict) or set(document) != {
            "schema_version", "trust_domain", "keys", "revoked_key_ids"
        }:
            raise RuntimeManifestTrustStoreError("invalid_trust_store_schema")
        if (
            isinstance(document["schema_version"], bool)
            or document["schema_version"] != 1
            or not isinstance(document["schema_version"], int)
        ):
            raise RuntimeManifestTrustStoreError("unsupported_trust_store_schema")
        trust_domain = document["trust_domain"]
        if (
            not isinstance(trust_domain, str)
            or not trust_domain.strip()
            or len(trust_domain) > 128
            or trust_domain != trust_domain.strip()
        ):
            raise RuntimeManifestTrustStoreError("invalid_trust_domain")

        raw_keys = document["keys"]
        if not isinstance(raw_keys, list) or not raw_keys:
            raise RuntimeManifestTrustStoreError("trust_store_keys_required")
        keys: dict[str, bytes] = {}
        for item in raw_keys:
            if not isinstance(item, dict) or set(item) != {
                "key_id", "algorithm", "public_key"
            }:
                raise RuntimeManifestTrustStoreError("invalid_trust_store_key")
            key_id = item["key_id"]
            encoded = item["public_key"]
            if not isinstance(key_id, str) or not _KEY_ID_PATTERN.fullmatch(key_id):
                raise RuntimeManifestTrustStoreError("invalid_trust_store_key_id")
            if key_id in keys:
                raise RuntimeManifestTrustStoreError("duplicate_trust_store_key_id")
            if item["algorithm"] != "Ed25519":
                raise RuntimeManifestTrustStoreError("unsupported_trust_store_algorithm")
            if not isinstance(encoded, str) or not _BASE64URL_PATTERN.fullmatch(encoded):
                raise RuntimeManifestTrustStoreError("invalid_trust_store_public_key")
            try:
                raw = base64.b64decode(encoded + "=", altchars=b"-_", validate=True)
            except (binascii.Error, ValueError) as exc:
                raise RuntimeManifestTrustStoreError("invalid_trust_store_public_key") from exc
            if len(raw) != 32 or base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != encoded:
                raise RuntimeManifestTrustStoreError("invalid_trust_store_public_key")
            keys[key_id] = raw

        raw_revoked = document["revoked_key_ids"]
        if not isinstance(raw_revoked, list):
            raise RuntimeManifestTrustStoreError("invalid_revoked_key_ids")
        revoked: set[str] = set()
        for key_id in raw_revoked:
            if not isinstance(key_id, str) or not _KEY_ID_PATTERN.fullmatch(key_id):
                raise RuntimeManifestTrustStoreError("invalid_revoked_key_id")
            if key_id in revoked:
                raise RuntimeManifestTrustStoreError("duplicate_revoked_key_id")
            if key_id not in keys:
                raise RuntimeManifestTrustStoreError("revoked_key_not_in_trust_store")
            revoked.add(key_id)

        active_keys = {key_id: value for key_id, value in keys.items() if key_id not in revoked}
        if not active_keys:
            raise RuntimeManifestTrustStoreError("no_active_trusted_keys")
        return cls(
            trust_domain=trust_domain,
            trusted_public_keys=MappingProxyType(active_keys),
            revoked_key_ids=frozenset(revoked),
        )

    def create_verifier(self, *, max_payload_bytes: int = 2 * 1024 * 1024) -> RuntimeManifestSignatureVerifier:
        """Create a verifier containing active keys only; revoked IDs fail closed."""
        return RuntimeManifestSignatureVerifier(
            trusted_public_keys=self.trusted_public_keys,
            max_payload_bytes=max_payload_bytes,
            trust_domain=self.trust_domain,
        )


class DurableManifestReplayStore:
    """Atomic JSON replay checkpoint, scoped to one trust domain.

    Instantiate one coordinator per application process and serialize all manifest
    acceptance through verify_and_record(). The initial checkpoint is provisioned
    explicitly by application setup; load never silently bootstraps missing state.
    """

    def __init__(self, path: str | os.PathLike[str], *, trust_domain: str) -> None:
        if not isinstance(trust_domain, str) or not trust_domain.strip() or trust_domain != trust_domain.strip():
            raise ValueError("trust_domain must be a non-empty trimmed string")
        self._path = Path(path)
        self._trust_domain = trust_domain
        self._lock = threading.RLock()

    @property
    def path(self) -> Path:
        return self._path

    def initialize(self) -> None:
        """Explicitly provision sequence zero; refuses overwrite or symlink targets."""
        with self._lock:
            self._validate_parent()
            if self._path.is_symlink() or self._path.exists():
                raise RuntimeManifestReplayStoreError("replay_state_already_exists")
            self._write_document({
                "schema_version": 1,
                "trust_domain": self._trust_domain,
                "initialized": True,
                "highest_sequence": 0,
                "last_payload_sha256": None,
            })

    def load(self) -> ManifestReplayState:
        with self._lock:
            document = self._read_document()
            if set(document) != {
                "schema_version", "trust_domain", "initialized",
                "highest_sequence", "last_payload_sha256"
            }:
                raise RuntimeManifestReplayStoreError("invalid_replay_state_schema")
            if (
                isinstance(document["schema_version"], bool)
                or not isinstance(document["schema_version"], int)
                or document["schema_version"] != 1
            ):
                raise RuntimeManifestReplayStoreError("unsupported_replay_state_schema")
            if document["trust_domain"] != self._trust_domain:
                raise RuntimeManifestReplayStoreError("replay_state_trust_domain_mismatch")
            initialized = document["initialized"]
            sequence = document["highest_sequence"]
            digest = document["last_payload_sha256"]
            if initialized is not True:
                raise RuntimeManifestReplayStoreError("replay_state_uninitialized")
            if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
                raise RuntimeManifestReplayStoreError("invalid_replay_state_sequence")
            if sequence == 0:
                if digest is not None:
                    raise RuntimeManifestReplayStoreError("invalid_replay_state_digest")
            elif not isinstance(digest, str) or not _DIGEST_PATTERN.fullmatch(digest):
                raise RuntimeManifestReplayStoreError("invalid_replay_state_digest")
            return ManifestReplayState(True, sequence, digest)

    def verify_and_record(
        self,
        verifier: RuntimeManifestSignatureVerifier,
        payload: bytes,
        envelope: Mapping[str, Any],
        *,
        now=None,
    ) -> VerifiedRuntimeManifest:
        """Verify against current durable state and atomically record a newer sequence."""
        if not isinstance(verifier, RuntimeManifestSignatureVerifier):
            raise TypeError("verifier must be a RuntimeManifestSignatureVerifier")
        if verifier.trust_domain != self._trust_domain:
            raise RuntimeManifestReplayStoreError("replay_state_trust_domain_mismatch")
        with self._lock:
            current = self.load()
            verified = verifier.verify(payload, envelope, replay_state=current, now=now)
            if verified.manifest_sequence > current.highest_sequence:
                self._write_document({
                    "schema_version": 1,
                    "trust_domain": self._trust_domain,
                    "initialized": True,
                    "highest_sequence": verified.manifest_sequence,
                    "last_payload_sha256": verified.payload_sha256,
                })
                # Read-after-write validates that persisted bytes match the contract.
                persisted = self.load()
                if (
                    persisted.highest_sequence != verified.manifest_sequence
                    or persisted.last_payload_sha256 != verified.payload_sha256
                ):
                    raise RuntimeManifestReplayStoreError("replay_state_write_verification_failed")
            return verified

    def _validate_parent(self) -> None:
        parent = self._path.parent
        if not parent.exists() or not parent.is_dir() or parent.is_symlink():
            raise RuntimeManifestReplayStoreError("replay_state_parent_unavailable")
        if self._path.is_symlink():
            raise RuntimeManifestReplayStoreError("replay_state_symlink_forbidden")

    def _read_document(self) -> dict[str, Any]:
        self._validate_parent()
        if self._path.is_symlink() or not self._path.is_file():
            raise RuntimeManifestReplayStoreError("replay_state_missing_or_not_regular")
        try:
            raw = self._path.read_bytes()
            if len(raw) > 64 * 1024:
                raise RuntimeManifestReplayStoreError("replay_state_too_large")
            document = json.loads(
                raw.decode("utf-8", errors="strict"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_nonfinite_number,
            )
        except RuntimeManifestReplayStoreError:
            raise
        except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
            raise RuntimeManifestReplayStoreError("replay_state_corrupt_or_unreadable") from exc
        if not isinstance(document, dict):
            raise RuntimeManifestReplayStoreError("invalid_replay_state_document")
        return document

    def _write_document(self, document: dict[str, Any]) -> None:
        self._validate_parent()
        encoded = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
        fd = -1
        temp_path: str | None = None
        try:
            fd, temp_path = tempfile.mkstemp(
                prefix=f".{self._path.name}.", suffix=".tmp", dir=str(self._path.parent)
            )
            if hasattr(os, "fchmod"):
                os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                fd = -1
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if self._path.is_symlink():
                raise RuntimeManifestReplayStoreError("replay_state_symlink_forbidden")
            os.replace(temp_path, self._path)
            temp_path = None
            try:
                directory_fd = os.open(self._path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                # Some supported filesystems/platforms do not permit directory fsync.
                pass
        except RuntimeManifestReplayStoreError:
            raise
        except OSError as exc:
            raise RuntimeManifestReplayStoreError("replay_state_persist_failed") from exc
        finally:
            if fd >= 0:
                os.close(fd)
            if temp_path is not None:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass


class RuntimeManifestReplayStateOwner:
    """Application-owned path and explicit lifecycle for durable replay state.

    The caller supplies the application's already-established state root. This
    owner creates a dedicated private child directory only when provision() is
    explicitly invoked. open_existing() never initializes missing state. Neither
    method is called by backend startup; acquisition orchestration must opt in
    only after release configuration and trust policy have been approved.
    """

    _DIRECTORY_NAME = "runtime-security"
    _STATE_FILE_NAME = "runtime-manifest-replay.json"

    def __init__(self, app_state_root: str | os.PathLike[str], *, trust_domain: str) -> None:
        if not isinstance(trust_domain, str) or not trust_domain.strip() or trust_domain != trust_domain.strip():
            raise ValueError("trust_domain must be a non-empty trimmed string")
        self._app_state_root = Path(app_state_root)
        self._directory = self._app_state_root / self._DIRECTORY_NAME
        self._store = DurableManifestReplayStore(
            self._directory / self._STATE_FILE_NAME,
            trust_domain=trust_domain,
        )

    @property
    def store_path(self) -> Path:
        """Return the fixed replay checkpoint path owned by this lifecycle."""
        return self._store.path

    def provision(self) -> DurableManifestReplayStore:
        """Explicitly create a private directory and sequence-zero checkpoint.

        This operation is intentionally not implicit in construction or loading.
        Existing state is never overwritten; a repeated call fails closed.
        """
        self._validate_app_state_root()
        try:
            if self._directory.is_symlink():
                raise RuntimeManifestReplayStoreError("replay_state_directory_symlink_forbidden")
            if not self._directory.exists():
                self._directory.mkdir(mode=0o700)
            if not self._directory.is_dir() or self._directory.is_symlink():
                raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable")
            mode = stat.S_IMODE(self._directory.stat(follow_symlinks=False).st_mode)
            if mode & 0o077:
                raise RuntimeManifestReplayStoreError("replay_state_directory_not_private")
        except RuntimeManifestReplayStoreError:
            raise
        except OSError as exc:
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable") from exc
        self._store.initialize()
        return self._store

    def open_existing(self) -> DurableManifestReplayStore:
        """Open only a provisioned private checkpoint; never bootstrap missing state."""
        self._validate_app_state_root()
        if self._directory.is_symlink() or not self._directory.is_dir():
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable")
        try:
            mode = stat.S_IMODE(self._directory.stat(follow_symlinks=False).st_mode)
        except OSError as exc:
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable") from exc
        if mode & 0o077:
            raise RuntimeManifestReplayStoreError("replay_state_directory_not_private")
        self._store.load()
        return self._store

    def _validate_app_state_root(self) -> None:
        if (
            self._app_state_root.is_symlink()
            or not self._app_state_root.exists()
            or not self._app_state_root.is_dir()
        ):
            raise RuntimeManifestReplayStoreError("app_state_root_unavailable")


class RuntimeManifestReplayStateOwner:
    """Own a private replay-state path without implicit provisioning."""

    _DIRECTORY_NAME = "runtime-security"
    _STATE_FILE_NAME = "runtime-manifest-replay.json"

    def __init__(self, app_state_root: str | os.PathLike[str], *, trust_domain: str) -> None:
        if not isinstance(trust_domain, str) or not trust_domain.strip() or trust_domain != trust_domain.strip():
            raise ValueError("trust_domain must be a non-empty trimmed string")
        self._app_state_root = Path(app_state_root)
        self._directory = self._app_state_root / self._DIRECTORY_NAME
        self._store = DurableManifestReplayStore(self._directory / self._STATE_FILE_NAME, trust_domain=trust_domain)

    @property
    def store_path(self) -> Path:
        return self._store.path

    def provision(self) -> DurableManifestReplayStore:
        """Explicitly create private storage; never overwrite an existing checkpoint."""
        self._validate_app_state_root()
        try:
            if self._directory.is_symlink():
                raise RuntimeManifestReplayStoreError("replay_state_directory_symlink_forbidden")
            if not self._directory.exists():
                self._directory.mkdir(mode=0o700)
            if not self._directory.is_dir() or self._directory.is_symlink():
                raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable")
            mode = stat.S_IMODE(self._directory.stat(follow_symlinks=False).st_mode)
            if mode & 0o077:
                raise RuntimeManifestReplayStoreError("replay_state_directory_not_private")
        except RuntimeManifestReplayStoreError:
            raise
        except OSError as exc:
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable") from exc
        self._store.initialize()
        return self._store

    def open_existing(self) -> DurableManifestReplayStore:
        """Open validated state only; missing state is never silently initialized."""
        self._validate_app_state_root()
        if self._directory.is_symlink() or not self._directory.is_dir():
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable")
        try:
            mode = stat.S_IMODE(self._directory.stat(follow_symlinks=False).st_mode)
        except OSError as exc:
            raise RuntimeManifestReplayStoreError("replay_state_directory_unavailable") from exc
        if mode & 0o077:
            raise RuntimeManifestReplayStoreError("replay_state_directory_not_private")
        self._store.load()
        return self._store

    def _validate_app_state_root(self) -> None:
        if self._app_state_root.is_symlink() or not self._app_state_root.exists() or not self._app_state_root.is_dir():
            raise RuntimeManifestReplayStoreError("app_state_root_unavailable")
