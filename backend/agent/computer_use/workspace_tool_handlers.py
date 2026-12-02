"""Trusted CU-F Workspace observation, proposal and approved Action handlers.

Provider-authored Action payloads are never executed directly. Mutations are
loaded from a separately approved immutable Operation and cross the canonical
ActionExecutor boundary; process execution remains unavailable here.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionExecutionOutcomeUnknown, ActionRequest
from agent.actions.validator import ActionValidator
from agent.computer_use.workspace_operation_store import WorkspaceOperationStore
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.trusted_tool_consumer import TrustedToolHandlerResult
from agent.core.request_state import RequestStateManager
from agent.workspace import WorkspaceManager


class WorkspaceToolError(ValueError):
    """A read-only Workspace Tool cannot prove its complete admission scope."""


class WorkspaceToolHandlers:
    """Bounded Workspace Tool handlers behind the trusted Local Agent."""

    MAX_PATH_LENGTH = 512
    MAX_DIRECTORY_ENTRIES = 128
    MAX_DIRECTORY_RESULT_BYTES = 24 * 1024
    MAX_FILE_BYTES = 32 * 1024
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
        self._action_executor = action_executor
        self._action_validator = action_validator

    @property
    def handlers(self) -> dict[str, Any]:
        handlers = {
            "inspect_workspace": self.inspect_workspace,
            "read_workspace_file": self.read_workspace_file,
            "propose_workspace_changes": self.propose_workspace_changes,
        }
        if self._action_executor is not None:
            handlers["execute_workspace_action"] = self.execute_workspace_action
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
        if any(part in {"", ".", ".."} for part in parts):
            if value != "." or not allow_root:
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
    def _assert_deadline(session: Mapping[str, Any]) -> None:
        value = session.get("deadline_at")
        if type(value) is not str or not value:
            raise WorkspaceToolError("workspace_session_deadline_missing")
        try:
            deadline = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise WorkspaceToolError("workspace_session_deadline_invalid") from exc
        if deadline.tzinfo is None or deadline.utcoffset() is None:
            raise WorkspaceToolError("workspace_session_deadline_invalid")
        if deadline.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            raise WorkspaceToolError("workspace_session_deadline_elapsed")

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

    def execute_workspace_action(
        self, call: ProviderToolCall, session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        """Execute only the exact Actions captured by a separately approved Operation."""
        if (
            not isinstance(call, ProviderToolCall)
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
        self._assert_deadline(session)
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
            lease_expiry = lease_expiry.astimezone(timezone.utc)
        except (TypeError, ValueError):
            self._workspace_operations.mark_execution_outcome_unknown(
                operation_id, expected_digest=digest, execution_lease_id=lease_id,
            )
            raise WorkspaceToolError("workspace_operation_execution_lease_invalid")

        started = False
        try:
            for request in requests:
                self._assert_fresh(call, binding, revision, workspace_id)
                if datetime.now(timezone.utc) >= lease_expiry:
                    raise WorkspaceToolError("workspace_operation_execution_deadline_elapsed")
                if self._workspace.get_workspace_identity() != workspace_id:
                    raise WorkspaceToolError("workspace_identity_changed_before_action")
                started = True
                result = self._action_executor.execute(request)
                if not result.success:
                    raise WorkspaceToolError("workspace_action_execution_failed")
                self._assert_fresh(call, binding, revision, workspace_id)
                if datetime.now(timezone.utc) >= lease_expiry:
                    raise WorkspaceToolError("workspace_operation_execution_deadline_elapsed")
            self._workspace_operations.finish_execution(
                operation_id,
                expected_digest=digest,
                execution_lease_id=lease_id,
                result_code="workspace_action_succeeded",
            )
        except ActionExecutionOutcomeUnknown:
            self._workspace_operations.mark_execution_outcome_unknown(
                operation_id, expected_digest=digest, execution_lease_id=lease_id,
            )
            raise WorkspaceToolError("workspace_action_outcome_unknown")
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
            except Exception:
                # A failed terminal write is intentionally left executing; startup
                # lease recovery will fence it as UNKNOWN and will never replay it.
                pass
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

