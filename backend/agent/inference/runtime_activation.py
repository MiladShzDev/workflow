"""Transactional activation, capability verification, rollback and recovery for managed runtimes.

The active pointer is the commit point. A durable last-known-good snapshot is
written before pointer replacement; the managed registry is reconciled from the
pointer by explicit recovery when a process stops between filesystem commits.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from agent.inference.runtime_file_lock import managed_runtime_file_lock
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)


class RuntimeActivationError(RuntimeError):
    """A runtime could not be safely activated, rolled back or recovered."""


HealthCheck = Callable[[Path], bool]
CapabilityProbe = Callable[[Path], set[str] | frozenset[str]]

MAX_RUNTIME_CAPABILITIES = 64
_CAPABILITY_ID_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")


class RuntimeActivationManager:
    """Own the active pointer and preserve one last-known-good activation.

    This manager is deliberately explicit: construction and recovery never run
    automatically. The caller supplies the complete dependency closure and
    release-reviewed health/capability probes.
    """

    POINTER_NAME = "active-runtime.json"
    BACKUP_NAME = "active-runtime.previous.json"
    _LOCK = threading.RLock()
    _MAX_POINTER_BYTES = 64 * 1024

    def __init__(self, *, app_state_root: str | Path, runtime_root: str | Path) -> None:
        state = Path(app_state_root).expanduser()
        runtime = Path(runtime_root).expanduser()
        if (
            not state.is_absolute()
            or state.is_symlink()
            or not state.is_dir()
            or not runtime.is_absolute()
            or runtime.is_symlink()
            or runtime.parent.resolve() != state.resolve()
            or (runtime.exists() and not runtime.is_dir())
        ):
            raise RuntimeActivationError("unsafe_runtime_activation_roots")
        self.app_state_root = state.resolve(strict=True)
        self.runtime_root = runtime
        self.registry = ManagedRuntimeRegistry(self.app_state_root)
        self.pointer_path = self.runtime_root / self.POINTER_NAME
        self.backup_path = self.runtime_root / self.BACKUP_NAME

    def activate(
        self,
        *,
        records: Sequence[RuntimeRecord],
        required_capabilities: Mapping[str, Sequence[str]],
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> Path:
        """Validate every package, persist the previous pointer, then activate."""
        with self._LOCK, managed_runtime_file_lock(self.app_state_root):
            normalized = self._validate_records(records)
            self._validate_callbacks(health_check, capability_probe)
            self._ensure_runtime_root()
            current = self._read_pointer(self.pointer_path, missing_ok=True)
            self._validate_candidate(normalized, required_capabilities, health_check, capability_probe)
            document = self._pointer_document(normalized)
            self._write_json_atomic(self.backup_path, {
                "schema_version": 1,
                "previous": current,
            })
            try:
                self._write_json_atomic(self.pointer_path, document)
            except RuntimeActivationError as commit_error:
                # os.replace() may have published the new pointer before the
                # following directory fsync failed. Reconcile that ambiguous
                # commit back to the previous durable pointer before returning
                # an activation failure to the caller.
                try:
                    self._restore_pointer(current)
                    self._sync_registry_from_pointer(current)
                except (
                    RuntimeActivationError,
                    ManagedRuntimeRegistryError,
                    OSError,
                    KeyError,
                ) as rollback_error:
                    # If pointer restoration cannot be confirmed, do not leave
                    # registry flags advertising a possibly uncommitted runtime.
                    try:
                        self._sync_registry_from_pointer(None)
                    except (
                        ManagedRuntimeRegistryError,
                        OSError,
                        KeyError,
                    ) as cleanup_error:
                        raise RuntimeActivationError(
                            "runtime_activation_commit_recovery_failed"
                        ) from cleanup_error
                    raise RuntimeActivationError(
                        "runtime_activation_commit_recovery_failed"
                    ) from rollback_error
                raise
            try:
                self._sync_registry(normalized, active=True)
            except Exception as exc:
                self._restore_pointer(current)
                self._sync_registry_from_pointer(current)
                raise RuntimeActivationError("runtime_registry_activation_sync_failed") from exc
            root = next(record for record in normalized if record.runtime_id == document["runtime_id"])
            return self._entrypoint_path(root)

    def rollback(
        self,
        *,
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> Path | None:
        """Restore the durable previous pointer and reconcile registry flags."""
        with self._LOCK, managed_runtime_file_lock(self.app_state_root):
            self._validate_callbacks(health_check, capability_probe)
            backup = self._read_json(self.backup_path, missing_ok=False)
            if (
                not isinstance(backup, dict)
                or set(backup) != {"schema_version", "previous"}
                or type(backup["schema_version"]) is not int
                or backup["schema_version"] != 1
            ):
                raise RuntimeActivationError("runtime_rollback_snapshot_invalid")
            previous = backup["previous"]
            if previous is not None:
                records = self._records_for_pointer(previous)
                self._validate_candidate(
                    records,
                    {record.runtime_id: () for record in records},
                    health_check,
                    capability_probe,
                )
            self._restore_pointer(previous)
            self._sync_registry_from_pointer(previous)
            if previous is None:
                return None
            root_record = next(
                record for record in self._records_for_pointer(previous)
                if record.runtime_id == previous["runtime_id"]
            )
            return self._entrypoint_path(root_record)

    def recover(
        self,
        *,
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> str:
        """Reconcile durable activation state, deactivating when backup is untrusted.

        A healthy current pointer is retained and the registry is synchronized.
        An unhealthy, corrupt or missing pointer is replaced only by a fully
        validated last-known-good snapshot. Invalid backup state never prevents
        deactivation of stale registry flags.
        """
        with self._LOCK, managed_runtime_file_lock(self.app_state_root):
            self._validate_callbacks(health_check, capability_probe)
            try:
                current = self._read_pointer(self.pointer_path, missing_ok=True)
            except RuntimeActivationError:
                current = None
            if current is not None:
                try:
                    records = self._records_for_pointer(current)
                    self._validate_candidate(
                        records,
                        {record.runtime_id: () for record in records},
                        health_check,
                        capability_probe,
                    )
                    self._sync_registry(records, active=True)
                    return "active"
                except (
                    RuntimeActivationError,
                    ManagedRuntimeRegistryError,
                    KeyError,
                    OSError,
                ):
                    pass

            previous = self._last_known_good_pointer(
                health_check=health_check,
                capability_probe=capability_probe,
            )
            try:
                self._restore_pointer(previous)
            except (RuntimeActivationError, OSError):
                # Never leave registry flags claiming an activation when the
                # durable pointer could not be safely replaced or removed.
                self._sync_registry_from_pointer(None)
                raise
            self._sync_registry_from_pointer(previous)
            return "rolled_back" if previous is not None else "deactivated"

    def _last_known_good_pointer(
        self,
        *,
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> dict[str, Any] | None:
        """Return only a schema-valid, installed and healthy previous snapshot."""
        try:
            backup = self._read_json(self.backup_path, missing_ok=True)
            if backup is None:
                return None
            if (
                not isinstance(backup, dict)
                or set(backup) != {"schema_version", "previous"}
                or type(backup["schema_version"]) is not int
                or backup["schema_version"] != 1
            ):
                return None
            previous = backup["previous"]
            if previous is None:
                return None
            records = self._records_for_pointer(previous)
            self._validate_candidate(
                records,
                {record.runtime_id: () for record in records},
                health_check,
                capability_probe,
            )
            return previous
        except (
            RuntimeActivationError,
            ManagedRuntimeRegistryError,
            KeyError,
            OSError,
            TypeError,
            ValueError,
        ):
            return None

    def _validate_records(self, records: Sequence[RuntimeRecord]) -> tuple[RuntimeRecord, ...]:
        if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
            raise RuntimeActivationError("runtime_activation_records_required")
        normalized = tuple(records)
        if any(not isinstance(record, RuntimeRecord) for record in normalized):
            raise RuntimeActivationError("runtime_activation_records_invalid")
        identities = [record.identity for record in normalized]
        runtime_ids = [record.runtime_id for record in normalized]
        targets = {record.target for record in normalized}
        if len(identities) != len(set(identities)) or len(runtime_ids) != len(set(runtime_ids)):
            raise RuntimeActivationError("duplicate_runtime_activation_record")
        if len(targets) != 1:
            raise RuntimeActivationError("runtime_activation_target_mismatch")
        root_records = [record for record in normalized if record.runtime_id == normalized[-1].runtime_id]
        if len(root_records) != 1:
            raise RuntimeActivationError("runtime_activation_root_ambiguous")
        for record in normalized:
            installed = self.registry.get(record.runtime_id, record.version, record.target)
            if installed != record:
                raise RuntimeActivationError("runtime_not_installed_or_registry_drift")
        return normalized

    @staticmethod
    def _validate_callbacks(health_check: HealthCheck, capability_probe: CapabilityProbe) -> None:
        if not callable(health_check) or not callable(capability_probe):
            raise RuntimeActivationError("runtime_probe_callbacks_required")

    def _validate_candidate(
        self,
        records: Sequence[RuntimeRecord],
        required_capabilities: Mapping[str, Sequence[str]],
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> None:
        if (
            not isinstance(required_capabilities, Mapping)
            or set(required_capabilities) - {record.runtime_id for record in records}
        ):
            raise RuntimeActivationError("runtime_capability_requirements_invalid")
        for record in records:
            self._contained_path(record.package_directory, directory=True)
            executable = self._contained_path(
                f"{record.package_directory}/{record.entrypoint}", directory=False
            )
            if not os.access(executable, os.X_OK):
                raise RuntimeActivationError("runtime_entrypoint_not_executable")
            try:
                healthy = health_check(executable)
            except Exception as exc:
                raise RuntimeActivationError("runtime_health_check_failed") from exc
            if healthy is not True:
                raise RuntimeActivationError("runtime_health_check_failed")
            try:
                actual = capability_probe(executable)
            except Exception as exc:
                raise RuntimeActivationError("runtime_capability_probe_failed") from exc
            if (
                not isinstance(actual, (set, frozenset))
                or len(actual) > MAX_RUNTIME_CAPABILITIES
                or any(
                    not isinstance(item, str)
                    or not _CAPABILITY_ID_PATTERN.fullmatch(item)
                    for item in actual
                )
            ):
                raise RuntimeActivationError("runtime_capability_probe_invalid")
            required = required_capabilities.get(record.runtime_id, ())
            if (
                not isinstance(required, Sequence)
                or isinstance(required, (str, bytes))
                or len(required) > MAX_RUNTIME_CAPABILITIES
                or any(
                    not isinstance(item, str)
                    or not _CAPABILITY_ID_PATTERN.fullmatch(item)
                    for item in required
                )
                or len(set(required)) != len(required)
            ):
                raise RuntimeActivationError("runtime_capability_requirements_invalid")
            if not set(required).issubset(actual):
                raise RuntimeActivationError("runtime_capability_mismatch")

    def _pointer_document(self, records: Sequence[RuntimeRecord]) -> dict[str, Any]:
        root = records[-1]
        return {
            "schema_version": 1,
            "runtime_id": root.runtime_id,
            "version": root.version,
            "manifest_sequence": root.manifest_sequence,
            "manifest_sha256": root.manifest_sha256,
            "packages": {record.runtime_id: record.package_directory for record in records},
            "entrypoints": {record.runtime_id: record.entrypoint for record in records},
        }

    def _records_for_pointer(self, pointer: Any) -> tuple[RuntimeRecord, ...]:
        if (
            not isinstance(pointer, dict)
            or set(pointer) != {
                "schema_version", "runtime_id", "version", "manifest_sequence",
                "manifest_sha256", "packages", "entrypoints",
            }
            or type(pointer["schema_version"]) is not int
            or pointer["schema_version"] != 1
            or not isinstance(pointer["runtime_id"], str)
            or not pointer["runtime_id"]
            or not isinstance(pointer["version"], str)
            or not pointer["version"]
            or isinstance(pointer["manifest_sequence"], bool)
            or not isinstance(pointer["manifest_sequence"], int)
            or pointer["manifest_sequence"] < 1
            or not isinstance(pointer["manifest_sha256"], str)
            or len(pointer["manifest_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in pointer["manifest_sha256"])
            or not isinstance(pointer["packages"], dict)
            or not isinstance(pointer["entrypoints"], dict)
            or set(pointer["packages"]) != set(pointer["entrypoints"])
            or any(not isinstance(key, str) or not key for key in pointer["packages"])
            or any(not isinstance(value, str) or not value for value in pointer["packages"].values())
            or any(not isinstance(value, str) or not value for value in pointer["entrypoints"].values())
        ):
            raise RuntimeActivationError("runtime_active_pointer_invalid")
        inventory = self.registry.list()
        selected: list[RuntimeRecord] = []
        for runtime_id, package_dir in pointer["packages"].items():
            entrypoint = pointer["entrypoints"].get(runtime_id)
            match = next(
                (
                    item for item in inventory
                    if item.runtime_id == runtime_id
                    and item.package_directory == package_dir
                    and item.entrypoint == entrypoint
                    and item.manifest_sequence == pointer["manifest_sequence"]
                    and item.manifest_sha256 == pointer["manifest_sha256"]
                ),
                None,
            )
            if match is None:
                raise RuntimeActivationError("runtime_active_pointer_registry_mismatch")
            selected.append(match)
        root = next(
            (item for item in selected if item.runtime_id == pointer["runtime_id"]),
            None,
        )
        if root is None or root.version != pointer["version"]:
            raise RuntimeActivationError("runtime_active_pointer_registry_mismatch")
        return tuple(selected)

    def _contained_path(self, relative: str, *, directory: bool) -> Path:
        path = PurePosixPath(relative)
        if (
            path.is_absolute()
            or not path.parts
            or any(part in ("", ".", "..") for part in relative.split("/"))
            or "\\" in relative
        ):
            raise RuntimeActivationError("runtime_managed_path_invalid")
        candidate = self.runtime_root.joinpath(*path.parts)
        try:
            resolved = candidate.resolve(strict=True)
            root = self.runtime_root.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise RuntimeActivationError("runtime_managed_path_missing") from exc
        if not resolved.is_relative_to(root) or candidate.is_symlink():
            raise RuntimeActivationError("runtime_managed_path_escape")
        if directory and not resolved.is_dir():
            raise RuntimeActivationError("runtime_package_directory_invalid")
        if not directory and (not resolved.is_file() or resolved.is_symlink()):
            raise RuntimeActivationError("runtime_entrypoint_invalid")
        return resolved

    def _entrypoint_path(self, record: RuntimeRecord) -> Path:
        return self._contained_path(
            f"{record.package_directory}/{record.entrypoint}", directory=False
        )

    def _ensure_runtime_root(self) -> None:
        if self.runtime_root.is_symlink():
            raise RuntimeActivationError("unsafe_runtime_root")
        self.runtime_root.mkdir(mode=0o700, parents=False, exist_ok=True)
        if not self.runtime_root.is_dir():
            raise RuntimeActivationError("unsafe_runtime_root")
        if os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeActivationError("runtime_root_permissions_rejected")

    def _read_pointer(self, path: Path, *, missing_ok: bool) -> dict[str, Any] | None:
        value = self._read_json(path, missing_ok=missing_ok)
        if value is None:
            return None
        if path == self.pointer_path:
            self._records_for_pointer(value)
        return value

    def _read_json(self, path: Path, *, missing_ok: bool) -> Any:
        if path.is_symlink():
            raise RuntimeActivationError("runtime_activation_state_symlink_rejected")
        if not path.exists():
            if missing_ok:
                return None
            raise RuntimeActivationError("runtime_activation_state_missing")
        if not path.is_file() or path.stat().st_size > self._MAX_POINTER_BYTES:
            raise RuntimeActivationError("runtime_activation_state_invalid")
        try:
            return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=self._reject_duplicates)
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            raise RuntimeActivationError("runtime_activation_state_invalid") from exc

    @staticmethod
    def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeActivationError("runtime_activation_duplicate_key")
            result[key] = value
        return result

    def _write_json_atomic(self, path: Path, document: Any) -> None:
        temporary: Path | None = None
        try:
            fd, raw = tempfile.mkstemp(prefix=f".{path.name}-", dir=self.runtime_root)
            temporary = Path(raw)
            if os.name != "nt":
                os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(document, stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            if path.is_symlink():
                raise RuntimeActivationError("runtime_activation_state_symlink_rejected")
            os.replace(temporary, path)
            if os.name != "nt":
                os.chmod(path, 0o600)
            self._fsync_runtime_directory()
        except RuntimeActivationError:
            raise
        except (OSError, ValueError) as exc:
            raise RuntimeActivationError("runtime_activation_state_write_failed") from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def _fsync_runtime_directory(self) -> None:
        if os.name == "nt":
            return
        try:
            descriptor = os.open(self.runtime_root, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        except OSError as exc:
            raise RuntimeActivationError(
                "runtime_activation_state_write_failed"
            ) from exc

    def _restore_pointer(self, pointer: dict[str, Any] | None) -> None:
        if pointer is None:
            if self.pointer_path.is_symlink():
                raise RuntimeActivationError("runtime_activation_state_symlink_rejected")
            existed = self.pointer_path.exists()
            self.pointer_path.unlink(missing_ok=True)
            if existed:
                # A durable deactivation requires persisting the directory-entry
                # removal, not merely unlinking the pointer in process memory.
                self._fsync_runtime_directory()
            return
        self._write_json_atomic(self.pointer_path, pointer)

    def _sync_registry(self, active_records: Sequence[RuntimeRecord], *, active: bool) -> None:
        active_identities = {record.identity for record in active_records}
        for record in active_records:
            self.registry.set_active(
                record.runtime_id, record.version, record.target, active
            )
        for existing in self.registry.list():
            if (
                existing.runtime_id in {record.runtime_id for record in active_records}
                and existing.target == active_records[0].target
                and existing.identity not in active_identities
                and existing.active
            ):
                self.registry.set_active(
                    existing.runtime_id, existing.version, existing.target, False
                )

    def _sync_registry_from_pointer(self, pointer: dict[str, Any] | None) -> None:
        if pointer is None:
            active_records: tuple[RuntimeRecord, ...] = ()
        else:
            active_records = self._records_for_pointer(pointer)
        selected = {record.identity for record in active_records}
        runtime_targets = (
            {(record.runtime_id, record.target) for record in active_records}
            if active_records else None
        )
        for record in self.registry.list():
            if record.active and (
                runtime_targets is None
                or (
                    (record.runtime_id, record.target) in runtime_targets
                    and record.identity not in selected
                )
            ):
                self.registry.set_active(record.runtime_id, record.version, record.target, False)
        for record in active_records:
            self.registry.set_active(record.runtime_id, record.version, record.target, True)
