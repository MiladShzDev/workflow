"""Trusted CU-F Workspace observation, proposal and approved execution handlers.

Provider-authored Action payloads and process commands are never executed
directly. Mutations and test runs require separate immutable approved Operations.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from agent.actions.executor import ActionExecutor
from agent.actions.models import (
    ActionExecutionOutcomeUnknown,
    ActionMutationContext,
    ActionRequest,
)
from agent.actions.validator import ActionValidator
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.trusted_tool_consumer import TrustedToolHandlerResult
from agent.computer_use.workspace_operation_store import WorkspaceOperationStore
from agent.core.request_state import RequestStateManager
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class WorkspaceToolError(ValueError):
    """A Workspace Tool cannot prove its complete admission or execution scope."""


class WorkspaceToolHandlers:
    """Bounded Workspace Tool handlers behind the trusted Local Agent."""

    MAX_PATH_LENGTH = 512
    MAX_DIRECTORY_ENTRIES = 128
    MAX_DIRECTORY_RESULT_BYTES = 24 * 1024
    MAX_FILE_BYTES = 32 * 1024
    MAX_TEST_FILE_BYTES = 512 * 1024
    MAX_TEST_OUTPUT_BYTES = 4 * 1024
    _DIRECTORY_FLAGS = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    _FILE_FLAGS = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
        workspace_operation_store: WorkspaceOperationStore,
        action_executor: ActionExecutor | None = None,
        action_validator: ActionValidator | None = None,
        process_manager: ProcessManager | None = None,
        workspace_action_execution_enabled: bool = False,
        workspace_test_executable: str | Path | None = None,
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be a WorkspaceManager")
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(workspace_operation_store, WorkspaceOperationStore):
            raise TypeError("workspace_operation_store must be a WorkspaceOperationStore")
        self._workspace = workspace_manager
        self._requests = request_state_manager
        self._sessions = session_store
        if (action_executor is None) != (action_validator is None):
            raise TypeError("ActionExecutor and ActionValidator must be configured together")
        if action_executor is not None and not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be an ActionExecutor")
        if action_validator is not None and not isinstance(action_validator, ActionValidator):
            raise TypeError("action_validator must be an ActionValidator")
        self._workspace_operations = workspace_operation_store
        if type(workspace_action_execution_enabled) is not bool:
            raise TypeError("workspace_action_execution_enabled must be a boolean")
        if workspace_action_execution_enabled and (
            action_executor is None or process_manager is None
        ):
            raise ValueError(
                "Workspace Action execution requires ActionExecutor, ActionValidator and ProcessManager"
            )
        self._action_executor = action_executor
        self._action_validator = action_validator
        self._workspace_action_execution_enabled = workspace_action_execution_enabled
        if process_manager is not None and not isinstance(process_manager, ProcessManager):
            raise TypeError("process_manager must be a ProcessManager")
        self._process_manager = process_manager
        if workspace_test_executable is None:
            self._workspace_test_executable = (
                None if getattr(sys, "frozen", False) else Path(sys.executable)
            )
        elif not isinstance(workspace_test_executable, (str, Path)):
            raise TypeError("workspace_test_executable must be a path")
        else:
            executable_path = Path(workspace_test_executable)
            if not executable_path.is_absolute():
                raise ValueError("workspace_test_executable must be absolute")
            self._workspace_test_executable = executable_path

    @property
    def handlers(self) -> dict[str, Any]:
        handlers = {
            "inspect_workspace": self.inspect_workspace,
            "read_workspace_file": self.read_workspace_file,
            "propose_workspace_changes": self.propose_workspace_changes,
        }
        if self._workspace_action_execution_enabled:
            handlers["execute_workspace_action"] = self.execute_workspace_action
        if (
            self._process_manager is not None
            and self._workspace_test_executable is not None
        ):
            handlers["run_workspace_tests"] = self.run_workspace_tests
        return handlers

    @classmethod
    def _relative_parts(cls, value: Any, *, allow_root: bool) -> tuple[str, ...]:
        if (
            type(value) is not str
            or not value
            or value != value.strip()
            or len(value) > cls.MAX_PATH_LENGTH
            or "\\" in value
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
            or "\x00" in value
        ):
            raise WorkspaceToolError("workspace_path_invalid")
        candidate = PurePosixPath(value)
        if candidate.is_absolute():
            raise WorkspaceToolError("workspace_path_outside_root")
        if value != "." and str(candidate) != value:
            raise WorkspaceToolError("workspace_path_not_canonical")
        parts = candidate.parts
        if any(part in {"", ".", ".."} for part in parts) and (
            value != "." or not allow_root
        ):
            raise WorkspaceToolError("workspace_path_outside_root")
        normalized = tuple(part for part in parts if part != ".")
        if not normalized and not allow_root:
            raise WorkspaceToolError("workspace_file_path_required")
        return normalized

    @staticmethod
    def _session_binding(
        call: ProviderToolCall,
        session: Any,
    ) -> tuple[dict[str, str], int, str]:
        if type(session) is not dict:
            raise WorkspaceToolError("workspace_session_snapshot_invalid")
        required = {
            "session_id": call.session_id,
            "status": "active",
            "cancellation_state": "not_cancelled",
            "active_iteration_id": call.iteration_id,
            "active_provider_interaction_id": call.provider_interaction_id,
            "active_tool_call_id": call.tool_call_id,
        }
        for field, expected in required.items():
            value = session.get(field)
            if type(value) is not str or value != expected:
                raise WorkspaceToolError("workspace_session_binding_invalid")
        revision = session.get("revision")
        workspace_id = session.get("workspace_id")
        if (
            type(revision) is not int
            or revision < 0
            or type(workspace_id) is not str
            or len(workspace_id) != 32
            or any(char not in "0123456789abcdef" for char in workspace_id)
        ):
            raise WorkspaceToolError("workspace_identity_or_revision_invalid")
        binding = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(type(value) is not str or not value.strip() for value in binding.values()):
            raise WorkspaceToolError("workspace_session_identity_incomplete")
        return binding, revision, workspace_id

    @staticmethod
    def _assert_deadline(session: Mapping[str, Any]) -> float:
        value = session.get("deadline_at")
        if type(value) is not str or not value:
            raise WorkspaceToolError("workspace_session_deadline_missing")
        try:
            deadline = datetime.fromisoformat(value.replace("Z", "+00:00"))  # noqa: FURB162 - retain Python 3.10 UTC-Z compatibility
        except ValueError as exc:
            raise WorkspaceToolError("workspace_session_deadline_invalid") from exc
        if deadline.tzinfo is None or deadline.utcoffset() is None:
            raise WorkspaceToolError("workspace_session_deadline_invalid")
        normalized_deadline = deadline.astimezone(UTC)
        if normalized_deadline <= datetime.now(UTC):
            raise WorkspaceToolError("workspace_session_deadline_elapsed")
        return normalized_deadline.timestamp()

    def _request_fence(self, binding: dict[str, str]) -> None:
        try:
            self._requests.run_computer_use_session_transition(
                binding["request_id"],
                session_binding=binding,
                transition=lambda _state: None,
            )
        except (RuntimeError, ValueError, TypeError) as exc:
            raise WorkspaceToolError("workspace_request_not_active") from exc

    def _workspace_root(self, expected_workspace_id: str) -> tuple[Path, int]:
        try:
            workspace_id = self._workspace.get_workspace_identity()
            configured = self._workspace.get_workspace()
            if (
                type(workspace_id) is not str
                or workspace_id != expected_workspace_id
                or not isinstance(configured, Path)
                or configured.is_symlink()
            ):
                raise WorkspaceToolError("workspace_identity_mismatch")
            root = configured.resolve(strict=True)
            if not root.is_dir():
                raise WorkspaceToolError("workspace_root_invalid")
            if self._workspace.get_workspace_identity() != expected_workspace_id:
                raise WorkspaceToolError("workspace_identity_changed")
            if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
                raise WorkspaceToolError("workspace_no_follow_unavailable")
            descriptor = os.open(root.anchor, self._DIRECTORY_FLAGS)
            try:
                for component in root.parts[1:]:
                    next_descriptor = os.open(
                        component, self._DIRECTORY_FLAGS, dir_fd=descriptor
                    )
                    os.close(descriptor)
                    descriptor = next_descriptor
                return root, descriptor
            except Exception:
                os.close(descriptor)
                raise
        except WorkspaceToolError:
            raise
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            raise WorkspaceToolError("workspace_root_unavailable") from exc

    @classmethod
    def _open_directory_chain(
        cls,
        root_fd: int,
        parts: tuple[str, ...],
    ) -> int:
        descriptor = os.dup(root_fd)
        try:
            for component in parts:
                next_descriptor = os.open(
                    component, cls._DIRECTORY_FLAGS, dir_fd=descriptor
                )
                os.close(descriptor)
                descriptor = next_descriptor
            return descriptor
        except Exception:
            os.close(descriptor)
            raise

    def _assert_fresh(
        self,
        call: ProviderToolCall,
        binding: dict[str, str],
        revision: int,
        workspace_id: str,
    ) -> None:
        self._request_fence(binding)
        try:
            current = self._sessions.get(call.session_id)
        except Exception as exc:
            raise WorkspaceToolError("workspace_session_reread_unavailable") from exc
        current_binding, current_revision, current_workspace_id = self._session_binding(
            call, current
        )
        self._assert_deadline(current)
        if (
            current_binding != binding
            or current_revision != revision
            or current_workspace_id != workspace_id
            or self._workspace.get_workspace_identity() != workspace_id
        ):
            raise WorkspaceToolError("workspace_scope_changed_during_read")

    def inspect_workspace(
        self,
        call: ProviderToolCall,
        session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        if not isinstance(call, ProviderToolCall) or call.tool_name != "inspect_workspace":
            raise TypeError("inspect_workspace requires its validated Tool Call")
        arguments = call.to_dict()["arguments"]
        parts = self._relative_parts(arguments.get("path"), allow_root=True)
        binding, revision, workspace_id = self._session_binding(call, session)
        self._assert_deadline(session)
        self._request_fence(binding)
        _root, root_fd = self._workspace_root(workspace_id)
        directory_fd = -1
        try:
            directory_fd = self._open_directory_chain(root_fd, parts)
            entries: list[dict[str, str]] = []
            with os.scandir(directory_fd) as iterator:
                for entry in iterator:
                    if len(entries) >= self.MAX_DIRECTORY_ENTRIES:
                        raise WorkspaceToolError("workspace_directory_entry_limit")
                    if entry.is_symlink():
                        raise WorkspaceToolError("workspace_directory_contains_symlink")
                    if entry.is_dir(follow_symlinks=False):
                        kind = "directory"
                    elif entry.is_file(follow_symlinks=False):
                        kind = "file"
                    else:
                        raise WorkspaceToolError("workspace_directory_contains_special_entry")
                    if (
                        not entry.name
                        or len(entry.name) > 255
                        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in entry.name)
                    ):
                        raise WorkspaceToolError("workspace_directory_entry_name_invalid")
                    entries.append({"name": entry.name, "type": kind})
            entries.sort(key=lambda item: (item["type"] != "directory", item["name"].casefold()))
            payload = {
                "workspace_id": workspace_id,
                "path": "/".join(parts) if parts else ".",
                "entries": entries,
            }
            encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if len(encoded) > self.MAX_DIRECTORY_RESULT_BYTES:
                raise WorkspaceToolError("workspace_directory_result_limit")
        except WorkspaceToolError:
            raise
        except OSError as exc:
            raise WorkspaceToolError("workspace_inspection_failed") from exc
        finally:
            if directory_fd >= 0:
                os.close(directory_fd)
            os.close(root_fd)
        self._assert_fresh(call, binding, revision, workspace_id)
        return TrustedToolHandlerResult(result=payload)

    def read_workspace_file(
        self,
        call: ProviderToolCall,
        session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        if not isinstance(call, ProviderToolCall) or call.tool_name != "read_workspace_file":
            raise TypeError("read_workspace_file requires its validated Tool Call")
        arguments = call.to_dict()["arguments"]
        parts = self._relative_parts(arguments.get("path"), allow_root=False)
        binding, revision, workspace_id = self._session_binding(call, session)
        self._assert_deadline(session)
        self._request_fence(binding)
        _root, root_fd = self._workspace_root(workspace_id)
        parent_fd = -1
        file_fd = -1
        try:
            parent_fd = self._open_directory_chain(root_fd, parts[:-1])
            file_fd = os.open(parts[-1], self._FILE_FLAGS, dir_fd=parent_fd)
            before = os.fstat(file_fd)
            if not stat.S_ISREG(before.st_mode):
                raise WorkspaceToolError("workspace_target_not_regular_file")
            if before.st_size < 0 or before.st_size > self.MAX_FILE_BYTES:
                raise WorkspaceToolError("workspace_file_size_limit")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(file_fd, min(8192, self.MAX_FILE_BYTES + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > self.MAX_FILE_BYTES:
                    raise WorkspaceToolError("workspace_file_size_limit")
                chunks.append(chunk)
            after = os.fstat(file_fd)
            raw = b"".join(chunks)
            if (
                not stat.S_ISREG(after.st_mode)
                or before.st_dev != after.st_dev
                or before.st_ino != after.st_ino
                or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns
                or len(raw) != after.st_size
            ):
                raise WorkspaceToolError("workspace_file_changed_during_read")
            try:
                content = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise WorkspaceToolError("workspace_file_not_utf8") from exc
            payload = {
                "workspace_id": workspace_id,
                "path": "/".join(parts),
                "content": content,
                "byte_length": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        except WorkspaceToolError:
            raise
        except OSError as exc:
            raise WorkspaceToolError("workspace_file_read_failed") from exc
        finally:
            if file_fd >= 0:
                os.close(file_fd)
            if parent_fd >= 0:
                os.close(parent_fd)
            os.close(root_fd)
        self._assert_fresh(call, binding, revision, workspace_id)
        return TrustedToolHandlerResult(result=payload)


    def propose_workspace_changes(
        self, call: ProviderToolCall, session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        """Create an immutable pending proposal; no filesystem side effect occurs."""
        if not isinstance(call, ProviderToolCall) or call.tool_name != "propose_workspace_changes":
            raise TypeError("propose_workspace_changes requires its validated Tool Call")
        binding, revision, workspace_id = self._session_binding(call, session)
        self._assert_deadline(session)
        self._request_fence(binding)
        if self._workspace.get_workspace_identity() != workspace_id:
            raise WorkspaceToolError("workspace_identity_mismatch")
        policy_fingerprint = hashlib.sha256(
            b"myagent-adr080-workspace-action-policy-v1"
        ).hexdigest()
        envelope, digest = WorkspaceOperationStore.build_envelope(
            proposal=call.to_dict()["arguments"],
            request_id=binding["request_id"],
            session_id=call.session_id,
            conversation_id=binding["conversation_id"],
            provider_id=binding["provider_id"],
            model_id=binding["model_id"],
            workspace_id=workspace_id,
            policy_fingerprint=policy_fingerprint,
        )
        idempotency_key = "workspace-tool:" + hashlib.sha256(
            json.dumps(
                [call.session_id, call.iteration_id, call.provider_interaction_id, call.tool_call_id],
                separators=(",", ":"), ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        record = self._workspace_operations.create(
            envelope=envelope, digest=digest, idempotency_key=idempotency_key,
        )
        try:
            self._assert_fresh(call, binding, revision, workspace_id)
        except WorkspaceToolError:
            self._workspace_operations.cancel_unconsumed_for_request(binding["request_id"])
            raise
        return TrustedToolHandlerResult(
            result={
                "workspace_operation": record,
                "approval_required": True,
                "computer_use_approval_is_not_sufficient": True,
            },
            operation_id=record["operation_id"],
        )


    @classmethod
    def _test_target_parts(cls, value: Any) -> tuple[str, ...]:
        parts = cls._relative_parts(value, allow_root=False)
        name = parts[-1]
        if (
            any(part.startswith("-") for part in parts)
            or not name.endswith(".py")
            or not name.startswith("test_")
        ):
            raise WorkspaceToolError("workspace_test_target_not_allowed")
        return parts

    @staticmethod
    def _test_command_arguments(target: str) -> list[str]:
        """Return the only command shape exposed by the Workspace test profile."""
        return [
            "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "--disable-warnings", "--maxfail=1", target,
        ]

    @classmethod
    def _bounded_test_output(cls, value: Any) -> tuple[str, bool]:
        if type(value) is not str:
            return "", False
        encoded = value.encode("utf-8", errors="replace")
        truncated = len(encoded) > cls.MAX_TEST_OUTPUT_BYTES
        return (
            encoded[:cls.MAX_TEST_OUTPUT_BYTES].decode("utf-8", errors="replace"),
            truncated,
        )

    def _workspace_test_target_digest(
        self, target: str, expected_workspace_id: str,
    ) -> str:
        parts = self._test_target_parts(target)
        root_fd = -1
        parent_fd = -1
        file_fd = -1
        try:
            _root, root_fd = self._workspace_root(expected_workspace_id)
            parent_fd = self._open_directory_chain(root_fd, parts[:-1])
            file_fd = os.open(parts[-1], self._FILE_FLAGS, dir_fd=parent_fd)
            before = os.fstat(file_fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > self.MAX_TEST_FILE_BYTES:
                raise WorkspaceToolError("workspace_test_target_not_bounded_regular_file")
            digest = hashlib.sha256()
            total = 0
            while True:
                chunk = os.read(file_fd, min(65536, self.MAX_TEST_FILE_BYTES + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > self.MAX_TEST_FILE_BYTES:
                    raise WorkspaceToolError("workspace_test_target_too_large")
                digest.update(chunk)
            after = os.fstat(file_fd)
            before_identity = (
                before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
            )
            after_identity = (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
            )
            if total != before.st_size or before_identity != after_identity:
                raise WorkspaceToolError("workspace_test_target_changed_during_read")
            if self._workspace.get_workspace_identity() != expected_workspace_id:
                raise WorkspaceToolError("workspace_identity_changed")
            return digest.hexdigest()
        except WorkspaceToolError:
            raise
        except OSError as exc:
            raise WorkspaceToolError("workspace_test_target_unavailable") from exc
        finally:
            for descriptor in (file_fd, parent_fd, root_fd):
                if descriptor >= 0:
                    os.close(descriptor)

    def run_workspace_tests(
        self, call: ProviderToolCall, session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        """Propose first; execute only the exact separately approved test Operation."""
        if (
            not isinstance(call, ProviderToolCall)
            or call.tool_name != "run_workspace_tests"
            or self._process_manager is None
            or self._workspace_test_executable is None
        ):
            raise WorkspaceToolError("workspace_test_runner_unavailable")
        arguments = call.to_dict().get("arguments")
        if type(arguments) is not dict or set(arguments) not in (
            {"target", "timeout_seconds"},
            {"target", "timeout_seconds", "operation_id", "operation_digest"},
        ):
            raise WorkspaceToolError("workspace_test_arguments_invalid")
        target = arguments.get("target")
        parts = self._test_target_parts(target)
        timeout_seconds = arguments.get("timeout_seconds")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 300:
            raise WorkspaceToolError("workspace_test_timeout_invalid")
        operation_id = arguments.get("operation_id")
        operation_digest = arguments.get("operation_digest")
        if (operation_id is None) != (operation_digest is None):
            raise WorkspaceToolError("workspace_test_operation_identity_incomplete")
        if operation_id is not None and (
            type(operation_id) is not str
            or not WorkspaceOperationStore._ID.fullmatch(operation_id)
            or type(operation_digest) is not str
            or not WorkspaceOperationStore._SHA256.fullmatch(operation_digest)
        ):
            raise WorkspaceToolError("workspace_test_operation_identity_invalid")

        binding, revision, workspace_id = self._session_binding(call, session)
        self._assert_deadline(session)
        self._request_fence(binding)
        target_sha256 = self._workspace_test_target_digest(target, workspace_id)
        self._assert_fresh(call, binding, revision, workspace_id)
        policy_fingerprint = hashlib.sha256(
            b"myagent-adr080-workspace-tests-policy-v1"
        ).hexdigest()

        if operation_id is None:
            envelope, digest = WorkspaceOperationStore.build_test_envelope(
                target="/".join(parts),
                target_sha256=target_sha256,
                deadline_seconds=timeout_seconds,
                request_id=binding["request_id"],
                session_id=call.session_id,
                conversation_id=binding["conversation_id"],
                provider_id=binding["provider_id"],
                model_id=binding["model_id"],
                workspace_id=workspace_id,
                policy_fingerprint=policy_fingerprint,
            )
            idempotency_key = "workspace-test-tool:" + hashlib.sha256(
                json.dumps(
                    [
                        call.session_id, call.iteration_id,
                        call.provider_interaction_id, call.tool_call_id,
                    ],
                    separators=(",", ":"), ensure_ascii=False,
                ).encode("utf-8")
            ).hexdigest()
            record = self._workspace_operations.create(
                envelope=envelope, digest=digest, idempotency_key=idempotency_key,
            )
            try:
                self._assert_fresh(call, binding, revision, workspace_id)
            except WorkspaceToolError:
                self._workspace_operations.cancel_unconsumed_for_request(
                    binding["request_id"]
                )
                raise
            return TrustedToolHandlerResult(
                result={
                    "workspace_operation": record,
                    "approval_required": True,
                    "separate_workspace_approval_required": True,
                    "test_profile": "python_pytest",
                },
                operation_id=record["operation_id"],
            )

        record = self._workspace_operations.get(operation_id)
        envelope = record.get("envelope") if type(record) is dict else None
        test_plan = envelope.get("test_plan") if type(envelope) is dict else None
        if (
            type(record) is not dict
            or record.get("status") != "approved"
            or record.get("operation_digest") != operation_digest
            or record.get("request_id") != binding["request_id"]
            or record.get("session_id") != call.session_id
            or record.get("conversation_id") != binding["conversation_id"]
            or record.get("provider_id") != binding["provider_id"]
            or record.get("model_id") != binding["model_id"]
            or record.get("workspace_id") != workspace_id
            or type(envelope) is not dict
            or envelope.get("operation_kind") != "workspace_tests"
            or envelope.get("policy_version") != WorkspaceOperationStore.TEST_POLICY_VERSION
            or envelope.get("policy_fingerprint") != policy_fingerprint
            or envelope.get("deadline_seconds") != timeout_seconds
            or not WorkspaceOperationStore.verify_digest(envelope, operation_digest)
            or type(test_plan) is not dict
            or set(test_plan) != {"profile", "target", "target_sha256"}
            or test_plan.get("profile") != "python_pytest"
            or test_plan.get("target") != "/".join(parts)
            or test_plan.get("target_sha256") != target_sha256
        ):
            raise WorkspaceToolError("workspace_test_operation_not_approved_or_scope_stale")

        executable = self._workspace_test_executable
        try:
            # Preserve the exact trusted interpreter path: resolving a venv
            # symlink can silently switch to a different runtime.
            if (
                not executable.is_absolute()
                or not executable.is_file()
                or not os.access(executable, os.X_OK)
            ):
                raise OSError("trusted Python executable unavailable")
        except (OSError, RuntimeError) as exc:
            raise WorkspaceToolError("workspace_test_runtime_unavailable") from exc

        claim = self._requests.run_computer_use_session_transition(
            binding["request_id"],
            session_binding=binding,
            transition=lambda _state: self._workspace_operations.claim_for_execution(
                operation_id,
                expected_digest=operation_digest,
                request_id=binding["request_id"],
                session_id=call.session_id,
                conversation_id=binding["conversation_id"],
                workspace_id=workspace_id,
                policy_fingerprint=policy_fingerprint,
            ),
        )
        lease_id = claim.get("execution_lease_id") if type(claim) is dict else None
        if type(lease_id) is not str or not WorkspaceOperationStore._SHA256.fullmatch(lease_id):
            raise WorkspaceToolError("workspace_test_execution_lease_missing")
        try:
            lease_expiry = datetime.fromisoformat(claim["execution_lease_expires_at"])
            if lease_expiry.tzinfo is None or lease_expiry.utcoffset() is None:
                raise ValueError("naive lease expiry")
            lease_expiry = lease_expiry.astimezone(UTC)
        except (KeyError, TypeError, ValueError):
            self._workspace_operations.mark_execution_outcome_unknown(
                operation_id,
                expected_digest=operation_digest,
                execution_lease_id=lease_id,
                result_code="workspace_tests_outcome_unknown",
            )
            return TrustedToolHandlerResult(
                result={"error_code": "workspace_test_execution_lease_invalid"},
                operation_id=operation_id,
                status="unknown",
                requires_reconciliation=True,
            )

        process_invoked = False
        try:
            self._assert_fresh(call, binding, revision, workspace_id)
            current_target_digest = self._workspace_test_target_digest(target, workspace_id)
            if current_target_digest != test_plan["target_sha256"]:
                raise WorkspaceToolError("workspace_test_target_changed_after_approval")
            root_path, root_fd = self._workspace_root(workspace_id)
            os.close(root_fd)
            deadline_epoch = lease_expiry.timestamp()
            remaining = deadline_epoch - time.time()
            if remaining < 1:
                raise WorkspaceToolError("workspace_test_execution_deadline_elapsed")
            effective_timeout = min(timeout_seconds, int(remaining))
            request_token = ProcessManager.set_request_id(binding["request_id"])
            try:
                process_invoked = True
                result = self._process_manager.run_with_deadline(
                    str(executable),
                    self._test_command_arguments("/".join(parts)),
                    root_path,
                    effective_timeout,
                    deadline_epoch=deadline_epoch,
                )
            finally:
                ProcessManager.reset_request_id(request_token)

            # Revalidate scope after every terminal process result, including a
            # non-zero exit. A stale Request/Session/Workspace makes the outcome
            # UNKNOWN rather than a reportable test failure.
            self._assert_fresh(call, binding, revision, workspace_id)
            if (
                result.success is True
                and result.process_started is True
                and result.return_code == 0
            ):
                self._workspace_operations.finish_execution(
                    operation_id,
                    expected_digest=operation_digest,
                    execution_lease_id=lease_id,
                    result_code="workspace_tests_succeeded",
                )
                stdout, stdout_truncated = self._bounded_test_output(result.stdout)
                stderr, stderr_truncated = self._bounded_test_output(result.stderr)
                return TrustedToolHandlerResult(
                    result={
                        "workspace_operation_id": operation_id,
                        "status": "succeeded",
                        "return_code": 0,
                        "stdout": stdout,
                        "stderr": stderr,
                        "output_truncated": stdout_truncated or stderr_truncated,
                    },
                    operation_id=operation_id,
                )

            if (
                result.process_started is True
                and (
                    result.timed_out is True
                    or result.cancelled is True
                    or result.deadline_expired is True
                    or result.return_code is None
                )
            ):
                self._workspace_operations.mark_execution_outcome_unknown(
                    operation_id,
                    expected_digest=operation_digest,
                    execution_lease_id=lease_id,
                    result_code="workspace_tests_outcome_unknown",
                )
                return TrustedToolHandlerResult(
                    result={
                        "workspace_operation_id": operation_id,
                        "error_code": "workspace_test_process_interrupted",
                        "process_started": True,
                        "timed_out": result.timed_out is True,
                        "cancelled": result.cancelled is True,
                        "deadline_expired": result.deadline_expired is True,
                    },
                    operation_id=operation_id,
                    status="unknown",
                    requires_reconciliation=True,
                )

            result_code = (
                "workspace_tests_failed"
                if result.process_started is True and result.return_code is not None
                else "workspace_tests_failed_before_start"
            )
            self._workspace_operations.finish_execution(
                operation_id,
                expected_digest=operation_digest,
                execution_lease_id=lease_id,
                result_code=result_code,
            )
            stdout, stdout_truncated = self._bounded_test_output(result.stdout)
            stderr, stderr_truncated = self._bounded_test_output(result.stderr)
            return TrustedToolHandlerResult(
                result={
                    "workspace_operation_id": operation_id,
                    "status": "failed",
                    "error_code": "workspace_test_process_failed",
                    "process_started": result.process_started is True,
                    "return_code": result.return_code,
                    "timed_out": result.timed_out is True,
                    "cancelled": result.cancelled is True,
                    "stdout": stdout,
                    "stderr": stderr,
                    "output_truncated": stdout_truncated or stderr_truncated,
                },
                operation_id=operation_id,
                status="failed",
            )
        except Exception as exc:  # noqa: BLE001 - execution may have partial effects; persist UNKNOWN
            try:
                if process_invoked:
                    self._workspace_operations.mark_execution_outcome_unknown(
                        operation_id,
                        expected_digest=operation_digest,
                        execution_lease_id=lease_id,
                        result_code="workspace_tests_outcome_unknown",
                    )
                    return TrustedToolHandlerResult(
                        result={
                            "workspace_operation_id": operation_id,
                            "error_code": "workspace_test_outcome_unknown",
                        },
                        operation_id=operation_id,
                        status="unknown",
                        requires_reconciliation=True,
                    )
                self._workspace_operations.finish_execution(
                    operation_id,
                    expected_digest=operation_digest,
                    execution_lease_id=lease_id,
                    result_code="workspace_tests_failed_before_start",
                )
            except Exception:  # noqa: BLE001 - preserve executing lease for startup UNKNOWN recovery
                # The durable record may remain executing until startup recovery;
                # report UNKNOWN rather than contradicting that ledger state.
                return TrustedToolHandlerResult(
                    result={
                        "workspace_operation_id": operation_id,
                        "error_code": "workspace_test_terminal_persistence_unavailable",
                    },
                    operation_id=operation_id,
                    status="unknown",
                    requires_reconciliation=True,
                )
            return TrustedToolHandlerResult(
                result={
                    "workspace_operation_id": operation_id,
                    "error_code": (
                        str(exc) if isinstance(exc, WorkspaceToolError)
                        else "workspace_test_execution_unavailable"
                    ),
                },
                operation_id=operation_id,
                status="failed",
            )

    def execute_workspace_action(
        self, call: ProviderToolCall, session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        """Execute only the exact Actions captured by a separately approved Operation."""
        if (
            not self._workspace_action_execution_enabled
            or not isinstance(call, ProviderToolCall)
            or call.tool_name != "execute_workspace_action"
            or self._action_executor is None
            or self._action_validator is None
        ):
            raise WorkspaceToolError("workspace_action_executor_unavailable")
        arguments = call.to_dict().get("arguments")
        if type(arguments) is not dict or set(arguments) != {"operation_id", "operation_digest"}:
            raise WorkspaceToolError("workspace_action_arguments_invalid")
        operation_id = arguments["operation_id"]
        digest = arguments["operation_digest"]
        if (
            type(operation_id) is not str
            or not WorkspaceOperationStore._ID.fullmatch(operation_id)
            or type(digest) is not str
            or not WorkspaceOperationStore._SHA256.fullmatch(digest)
        ):
            raise WorkspaceToolError("workspace_action_identity_invalid")

        binding, revision, workspace_id = self._session_binding(call, session)
        session_deadline_epoch = self._assert_deadline(session)
        self._request_fence(binding)
        if self._workspace.get_workspace_identity() != workspace_id:
            raise WorkspaceToolError("workspace_identity_mismatch")

        record = self._workspace_operations.get(operation_id)
        if (
            type(record) is not dict
            or record.get("status") != "approved"
            or record.get("operation_digest") != digest
            or record.get("request_id") != binding["request_id"]
            or record.get("session_id") != call.session_id
            or record.get("conversation_id") != binding["conversation_id"]
            or record.get("provider_id") != binding["provider_id"]
            or record.get("model_id") != binding["model_id"]
            or record.get("workspace_id") != workspace_id
        ):
            raise WorkspaceToolError("workspace_operation_not_approved_or_scope_stale")
        envelope = record.get("envelope")
        policy_fingerprint = hashlib.sha256(
            b"myagent-adr080-workspace-action-policy-v1"
        ).hexdigest()
        if (
            type(envelope) is not dict
            or envelope.get("policy_fingerprint") != policy_fingerprint
            or envelope.get("workspace_id") != workspace_id
            or not WorkspaceOperationStore.verify_digest(envelope, digest)
        ):
            raise WorkspaceToolError("workspace_operation_policy_or_digest_invalid")
        actions = envelope.get("actions")
        if type(actions) is not list or not actions:
            raise WorkspaceToolError("workspace_operation_actions_invalid")

        # Validate the complete immutable Action set before consuming approval or
        # allowing the first side effect. Provider arguments never supply Actions.
        requests: list[ActionRequest] = []
        for item in actions:
            if type(item) is not dict or set(item) != {"name", "parameters"}:
                raise WorkspaceToolError("workspace_operation_action_shape_invalid")
            name, parameters = item["name"], item["parameters"]
            if type(name) is not str or type(parameters) is not dict:
                raise WorkspaceToolError("workspace_operation_action_shape_invalid")
            request = ActionRequest(name=name, parameters=dict(parameters), request_id=binding["request_id"])
            validation = self._action_validator.validate(request)
            if not validation.success:
                raise WorkspaceToolError("workspace_operation_action_validation_rejected")
            requests.append(request)

        # Claim under the Request cancellation lock. The callback performs only
        # bounded local ledger persistence; Action dispatch always happens outside it.
        claim = self._requests.run_computer_use_session_transition(
            binding["request_id"],
            session_binding=binding,
            transition=lambda _state: self._workspace_operations.claim_for_execution(
                operation_id,
                expected_digest=digest,
                request_id=binding["request_id"],
                session_id=call.session_id,
                conversation_id=binding["conversation_id"],
                workspace_id=workspace_id,
                policy_fingerprint=policy_fingerprint,
            ),
        )
        lease_id = claim.get("execution_lease_id") if type(claim) is dict else None
        if type(lease_id) is not str or not WorkspaceOperationStore._SHA256.fullmatch(lease_id):
            raise WorkspaceToolError("workspace_operation_execution_lease_missing")

        lease_expiry_value = claim.get("execution_lease_expires_at")
        try:
            lease_expiry = datetime.fromisoformat(lease_expiry_value)
            if lease_expiry.tzinfo is None or lease_expiry.utcoffset() is None:
                raise ValueError("naive lease expiry")
            lease_expiry = lease_expiry.astimezone(UTC)
        except (TypeError, ValueError):
            self._workspace_operations.mark_execution_outcome_unknown(
                operation_id, expected_digest=digest, execution_lease_id=lease_id,
            )
            raise WorkspaceToolError("workspace_operation_execution_lease_invalid")

        if self._process_manager is None:
            self._workspace_operations.mark_execution_outcome_unknown(
                operation_id, expected_digest=digest, execution_lease_id=lease_id,
            )
            raise WorkspaceToolError("workspace_action_mutation_guard_unavailable")
        mutation_context = ActionMutationContext(
            process_manager=self._process_manager,
            request_id=binding["request_id"],
            deadline_epoch=min(lease_expiry.timestamp(), session_deadline_epoch),
        )
        for request in requests:
            request.trusted_context = mutation_context

        started = False
        try:
            # Bind every ActionExecutor-dispatched child process to the owning
            # Request. Request cancellation can then terminate registered process
            # groups and the ProcessManager admission lock prevents a late spawn.
            request_token = ProcessManager.set_request_id(binding["request_id"])
            try:
                for request in requests:
                    self._assert_fresh(call, binding, revision, workspace_id)
                    if datetime.now(UTC) >= lease_expiry:
                        raise WorkspaceToolError("workspace_operation_execution_deadline_elapsed")
                    if self._workspace.get_workspace_identity() != workspace_id:
                        raise WorkspaceToolError("workspace_identity_changed_before_action")
                    started = True
                    result = self._action_executor.execute(request)
                    if not result.success:
                        raise WorkspaceToolError("workspace_action_execution_failed")
                    self._assert_fresh(call, binding, revision, workspace_id)
                    if datetime.now(UTC) >= lease_expiry:
                        raise WorkspaceToolError("workspace_operation_execution_deadline_elapsed")
            finally:
                ProcessManager.reset_request_id(request_token)
            self._workspace_operations.finish_execution(
                operation_id,
                expected_digest=digest,
                execution_lease_id=lease_id,
                result_code="workspace_action_succeeded",
            )
        except ActionExecutionOutcomeUnknown:
            try:
                self._workspace_operations.mark_execution_outcome_unknown(
                    operation_id, expected_digest=digest, execution_lease_id=lease_id,
                )
            except Exception:  # noqa: BLE001, S110 - startup reconciles the durable execution lease
                # Expired/unavailable terminal persistence is reconciled by startup.
                pass
            return TrustedToolHandlerResult(
                result={"workspace_operation_id": operation_id,
                        "error_code": "workspace_action_outcome_unknown"},
                operation_id=operation_id,
                status="unknown",
                requires_reconciliation=True,
            )
        except Exception as exc:
            try:
                if started:
                    self._workspace_operations.mark_execution_outcome_unknown(
                        operation_id, expected_digest=digest, execution_lease_id=lease_id,
                    )
                else:
                    self._workspace_operations.finish_execution(
                        operation_id,
                        expected_digest=digest,
                        execution_lease_id=lease_id,
                        result_code="workspace_action_failed_before_effect",
                    )
            except Exception:  # noqa: BLE001, S110 - startup reconciles the durable execution lease
                # A failed terminal write is intentionally left executing; startup
                # lease recovery will fence it as UNKNOWN and will never replay it.
                pass
            if started:
                return TrustedToolHandlerResult(
                    result={"workspace_operation_id": operation_id,
                            "error_code": "workspace_action_outcome_unknown"},
                    operation_id=operation_id,
                    status="unknown",
                    requires_reconciliation=True,
                )
            if isinstance(exc, WorkspaceToolError):
                raise
            raise WorkspaceToolError("workspace_action_execution_unavailable") from exc

        return TrustedToolHandlerResult(
            result={
                "workspace_operation_id": operation_id,
                "status": "succeeded",
                "executed_action_count": len(requests),
            },
            operation_id=operation_id,
        )

