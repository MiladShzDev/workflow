from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from dataclasses import dataclass
from typing import Any

from agent.workspace import ProjectWorkspace
from agent.domain.models import Task, TaskStatus
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.task_graph import TaskGraph
from agent.domain.project_executable_operation import ProjectExecutableOperation, ProjectExecutableOperationBinding, ProjectExecutableOperationKind
from agent.actions.models import ActionRequest
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)


MAX_SERIALIZED_BYTES = 256 * 1024
_SCHEMA_VERSION = 1


class ProjectExecutionStatePersistenceError(ValueError):
    """Raised when project execution state is missing, corrupt, unsafe, or invalid."""


@dataclass(frozen=True, slots=True)
class PendingRevisionActivation:
    state: ProjectExecutionState
    model: ProjectExecutionModel
    operation_binding: ProjectExecutableOperationBinding


class ProjectExecutionStateStore:
    """Bounded, atomic persistence for one project execution state."""

    FILE_NAME = "project-execution-state.json"
    PENDING_REVISION_FILE_NAME = "pending-revision-activation.json"

    def __init__(self, workspace: ProjectWorkspace, *, filename: str = FILE_NAME) -> None:
        if not isinstance(workspace, ProjectWorkspace):
            raise TypeError("workspace must be ProjectWorkspace")
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("filename must not be empty")
        if "/" in filename or "\\" in filename or filename in {".", ".."}:
            raise ValueError("filename must be a simple file name")
        self._workspace = workspace
        self._path = workspace.state_path / filename
        self._validate_workspace_boundary()

    def save(self, state: ProjectExecutionState, *, model: ProjectExecutionModel | None = None, operation_binding: ProjectExecutableOperationBinding | None = None) -> None:
        if not isinstance(state, ProjectExecutionState):
            raise TypeError("state must be ProjectExecutionState")
        if state.project_id != self._workspace.project_id or state.workspace_id != self._workspace.workspace_id:
            raise ProjectExecutionStatePersistenceError("execution state identity does not match workspace")
        if model is not None:
            if not isinstance(model, ProjectExecutionModel):
                raise TypeError("model must be ProjectExecutionModel")
            if model.project_id != state.project_id or model.plan_id != state.plan_id:
                raise ProjectExecutionStatePersistenceError("execution model identity does not match state")
        if operation_binding is not None:
            if not isinstance(operation_binding, ProjectExecutableOperationBinding):
                raise TypeError("operation_binding must be ProjectExecutableOperationBinding")
            if model is None or not operation_binding.matches_model(model, state.workspace_id):
                raise ProjectExecutionStatePersistenceError("operation binding does not match execution model")
        self._validate_workspace_boundary()
        active_plan_snapshot = None if model is None else self._encode_model(model)
        active_operation_binding = None if operation_binding is None else self._encode_operation_binding(operation_binding)
        if self._path.exists():
            try:
                existing = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(existing, dict):
                    if model is None and set(existing) in (
                        {"schema_version", "state", "active_plan_snapshot"},
                        {"schema_version", "state", "active_plan_snapshot", "active_operation_binding"},
                        {"schema_version", "state", "active_plan_snapshot", "active_operation_binding", "pending_revision_activation"},
                    ):
                        active_plan_snapshot = existing["active_plan_snapshot"]
                    if operation_binding is None and set(existing) in (
                        {"schema_version", "state", "active_plan_snapshot", "active_operation_binding"},
                        {"schema_version", "state", "active_plan_snapshot", "active_operation_binding", "pending_revision_activation"},
                    ):
                        active_operation_binding = existing["active_operation_binding"]
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise ProjectExecutionStatePersistenceError("existing execution state artifact is unreadable") from exc
        document = {
            "schema_version": _SCHEMA_VERSION,
            "state": self._encode_state(state),
            "active_plan_snapshot": active_plan_snapshot,
        }
        if self._path.exists():
            try:
                existing = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(existing, dict) and "pending_revision_activation" in existing:
                    document["pending_revision_activation"] = existing["pending_revision_activation"]
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise ProjectExecutionStatePersistenceError("existing execution state artifact is unreadable") from exc
        if active_operation_binding is not None:
            document["active_operation_binding"] = active_operation_binding
        encoded = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
        self._atomic_replace(encoded)

    def load(self) -> ProjectExecutionState | None:
        self._validate_workspace_boundary()
        if not self._path.exists():
            return None
        if self._path.is_symlink():
            raise ProjectExecutionStatePersistenceError("execution state artifact cannot be a symlink")
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except ProjectExecutionStatePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state is unreadable or corrupt") from exc
        if not isinstance(document, dict) or set(document) not in (
            {"schema_version", "state"},
            {"schema_version", "state", "active_plan_snapshot"},
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding"},
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding", "pending_revision_activation"},
        ):
            raise ProjectExecutionStatePersistenceError("execution state document is malformed")
        if document["schema_version"] != _SCHEMA_VERSION:
            raise ProjectExecutionStatePersistenceError("execution state schema is invalid")
        try:
            return self._decode_state(document["state"])
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state failed validation") from exc

    def load_active_plan_model(self) -> ProjectExecutionModel | None:
        self._validate_workspace_boundary()
        if not self._path.exists():
            return None
        if self._path.is_symlink():
            raise ProjectExecutionStatePersistenceError("execution state artifact cannot be a symlink")
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except ProjectExecutionStatePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state is unreadable or corrupt") from exc
        if not isinstance(document, dict) or set(document) not in (
            {"schema_version", "state", "active_plan_snapshot"},
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding"},
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding", "pending_revision_activation"},
        ):
            return None
        if document["schema_version"] != _SCHEMA_VERSION:
            raise ProjectExecutionStatePersistenceError("execution state schema is invalid")
        snapshot = document["active_plan_snapshot"]
        if snapshot is None:
            return None
        try:
            return self._decode_model(snapshot)
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectExecutionStatePersistenceError("active plan snapshot failed validation") from exc

    def load_active_operation_binding(self) -> ProjectExecutableOperationBinding | None:
        self._validate_workspace_boundary()
        if not self._path.exists():
            return None
        try:
            document = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state is unreadable or corrupt") from exc
        if not isinstance(document, dict) or set(document) not in (
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding"},
            {"schema_version", "state", "active_plan_snapshot", "active_operation_binding", "pending_revision_activation"},
        ):
            return None
        if document["schema_version"] != _SCHEMA_VERSION:
            raise ProjectExecutionStatePersistenceError("execution state schema is invalid")
        payload = document["active_operation_binding"]
        if payload is None:
            return None
        try:
            return self._decode_operation_binding(payload)
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectExecutionStatePersistenceError("active operation binding failed validation") from exc

    @property
    def _pending_revision_path(self) -> Path:
        return self._workspace.state_path / self.PENDING_REVISION_FILE_NAME

    def save_pending_revision_activation(
        self,
        state: ProjectExecutionState,
        *,
        model: ProjectExecutionModel,
        operation_binding: ProjectExecutableOperationBinding,
    ) -> None:
        if state.project_version is None or state.project_revision_id is None:
            raise ProjectExecutionStatePersistenceError("pending revision activation requires a project-version-bound state")
        if model.project_id != state.project_id or model.plan_id != state.plan_id:
            raise ProjectExecutionStatePersistenceError("pending revision model identity does not match state")
        if not operation_binding.matches_model(model, state.workspace_id):
            raise ProjectExecutionStatePersistenceError("pending revision operation binding does not match model")
        self._validate_workspace_boundary()
        payload = {
            "schema_version": _SCHEMA_VERSION,
            "pending_revision_activation": {
                "state": self._encode_state(state),
                "model": self._encode_model(model),
                "operation_binding": self._encode_operation_binding(operation_binding),
            },
        }
        encoded = json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise ProjectExecutionStatePersistenceError("pending revision activation exceeds size limit")
        self._atomic_replace_path(self._pending_revision_path, encoded)
        document = self._read_document()
        document["pending_revision_activation"] = payload["pending_revision_activation"]
        self._write_document(document)

    def load_pending_revision_activation(self) -> PendingRevisionActivation | None:
        self._validate_workspace_boundary()
        path = self._pending_revision_path
        if path.exists():
            if path.is_symlink():
                raise ProjectExecutionStatePersistenceError("pending revision activation artifact cannot be a symlink")
            try:
                raw = path.read_bytes()
                if len(raw) > MAX_SERIALIZED_BYTES:
                    raise ProjectExecutionStatePersistenceError("pending revision activation exceeds size limit")
                document = json.loads(raw.decode("utf-8"))
            except ProjectExecutionStatePersistenceError:
                raise
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise ProjectExecutionStatePersistenceError("pending revision activation is unreadable or corrupt") from exc
            if not isinstance(document, dict) or set(document) != {"schema_version", "pending_revision_activation"}:
                raise ProjectExecutionStatePersistenceError("pending revision activation document is malformed")
            if document["schema_version"] != _SCHEMA_VERSION:
                raise ProjectExecutionStatePersistenceError("pending revision activation schema is invalid")
            return self._decode_pending_revision_activation(document["pending_revision_activation"])
        if not self._path.exists():
            return None
        document = self._read_document()
        payload = document.get("pending_revision_activation")
        if payload is None:
            return None
        return self._decode_pending_revision_activation(payload)

    def _decode_pending_revision_activation(self, payload: Any) -> PendingRevisionActivation:
        if not isinstance(payload, dict) or set(payload) != {"state", "model", "operation_binding"}:
            raise ProjectExecutionStatePersistenceError("pending revision activation record is malformed")
        try:
            state = self._decode_state(payload["state"])
            model = self._decode_model(payload["model"])
            operation_binding = self._decode_operation_binding(payload["operation_binding"])
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectExecutionStatePersistenceError("pending revision activation record failed validation") from exc
        if state.project_version is None or state.project_revision_id is None:
            raise ProjectExecutionStatePersistenceError("pending revision activation state is not version-bound")
        if model.project_id != state.project_id or model.plan_id != state.plan_id:
            raise ProjectExecutionStatePersistenceError("pending revision model identity does not match state")
        if not operation_binding.matches_model(model, state.workspace_id):
            raise ProjectExecutionStatePersistenceError("pending revision operation binding does not match model")
        return PendingRevisionActivation(state=state, model=model, operation_binding=operation_binding)

    def activate_pending_revision(
        self,
        *,
        expected_project_version: str,
        expected_project_revision_id: str,
    ) -> PendingRevisionActivation:
        pending = self.load_pending_revision_activation()
        if pending is None:
            raise ProjectExecutionStatePersistenceError("pending revision activation is missing")
        if pending.state.project_version != expected_project_version:
            raise ProjectExecutionStatePersistenceError("pending revision project version does not match expected version")
        if pending.state.project_revision_id != expected_project_revision_id:
            raise ProjectExecutionStatePersistenceError("pending revision identity does not match expected revision")
        document = self._read_document()
        document["state"] = self._encode_state(pending.state)
        document["active_plan_snapshot"] = self._encode_model(pending.model)
        document["active_operation_binding"] = self._encode_operation_binding(pending.operation_binding)
        document.pop("pending_revision_activation", None)
        self._write_document(document)
        self._remove_path_if_exists(self._pending_revision_path)
        return pending

    def clear_pending_revision_activation(self) -> None:
        self._validate_workspace_boundary()
        self._remove_path_if_exists(self._pending_revision_path)

    def _read_document(self) -> dict[str, Any]:
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except ProjectExecutionStatePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state is unreadable or corrupt") from exc
        if not isinstance(document, dict) or document.get("schema_version") != _SCHEMA_VERSION:
            raise ProjectExecutionStatePersistenceError("execution state schema is invalid")
        return document

    def _write_document(self, document: dict[str, Any]) -> None:
        encoded = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
        self._atomic_replace(encoded)

    def exists(self) -> bool:
        self._validate_workspace_boundary()
        return self._path.exists()

    def _validate_workspace_boundary(self) -> None:
        root = self._workspace.root_path
        state_dir = self._workspace.state_path
        if root.is_symlink() or state_dir.is_symlink():
            raise ProjectExecutionStatePersistenceError("workspace state boundary cannot contain symlinks")
        try:
            root_resolved = root.resolve()
            state_resolved = state_dir.resolve()
            state_resolved.relative_to(root_resolved)
            self._path.relative_to(state_dir)
        except (OSError, ValueError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state path escapes workspace boundary") from exc
        if not state_dir.exists() or not state_dir.is_dir():
            raise ProjectExecutionStatePersistenceError("workspace state directory is unavailable")

    @staticmethod
    def _encode_task(task: ProjectTaskExecutionState) -> dict[str, Any]:
        return {
            "task_id": task.task_id,
            "status": task.status.value,
            "attempt_count": task.attempt_count,
            "last_error": task.last_error,
            "verification_status": task.verification_status.value,
            "verification_reason": task.verification_reason,
        }

    @classmethod
    def _encode_state(cls, state: ProjectExecutionState) -> dict[str, Any]:
        return {
            "project_id": state.project_id,
            "workspace_id": state.workspace_id,
            "plan_id": state.plan_id,
            "status": state.status.value,
            "current_phase_id": state.current_phase_id,
            "current_batch_id": state.current_batch_id,
            "active_task_id": state.active_task_id,
            "project_version": state.project_version,
            "project_revision_id": state.project_revision_id,
            "tasks": [cls._encode_task(task) for task in state.tasks],
            "verification_status": state.verification_status.value,
            "verification_reason": state.verification_reason,
            "recovery_attempts": state.recovery_attempts,
            "replan_attempts": state.replan_attempts,
            "plan_revision_id": state.plan_revision_id,
            "execution_lineage_id": state.execution_lineage_id,
            "active_revision": (
                None
                if state.active_revision is None
                else {
                    "revision_id": state.active_revision.revision_id,
                    "project_id": state.active_revision.project_id,
                    "mission_id": state.active_revision.mission_id,
                    "workspace_id": state.active_revision.workspace_id,
                    "execution_lineage_id": state.active_revision.execution_lineage_id,
                    "parent_revision_id": state.active_revision.parent_revision_id,
                    "parent_plan_id": state.active_revision.parent_plan_id,
                    "plan_id": state.active_revision.plan_id,
                    "revision_number": state.active_revision.revision_number,
                    "triggering_task_id": state.active_revision.triggering_task_id,
                    "triggering_request_id": state.active_revision.triggering_request_id,
                    "replan_attempt": state.active_revision.replan_attempt,
                }
            ),
        }

    @staticmethod
    def _encode_task_definition(task: Task) -> dict[str, Any]:
        return {
            "id": task.id, "mission_id": task.mission_id, "project_id": task.project_id,
            "title": task.title, "description": task.description,
            "acceptance_criteria": list(task.acceptance_criteria),
            "depends_on": list(task.depends_on), "status": task.status.value,
        }

    @classmethod
    def _encode_model(cls, model: ProjectExecutionModel) -> dict[str, Any]:
        graph = model.task_graph
        return {
            "plan_id": model.plan_id, "project_id": model.project_id,
            "task_graph": {
                "id": graph.id, "mission_id": graph.mission_id, "project_id": graph.project_id,
                "tasks": [cls._encode_task_definition(task) for task in graph.tasks],
                "max_parallelism": graph.max_parallelism, "max_tasks": graph.max_tasks,
                "max_dependencies_per_task": graph.max_dependencies_per_task,
            },
            "phases": [{"id": p.id, "order": p.order, "batch_ids": list(p.batch_ids)} for p in model.phases],
            "batches": [{"id": b.id, "phase_id": b.phase_id, "order": b.order, "task_ids": list(b.task_ids)} for b in model.batches],
        }

    @staticmethod
    def _decode_model(payload: Any) -> ProjectExecutionModel:
        if not isinstance(payload, dict) or set(payload) != {"plan_id", "project_id", "task_graph", "phases", "batches"}:
            raise ValueError("active plan snapshot is malformed")
        graph_payload = payload["task_graph"]
        if not isinstance(graph_payload, dict) or set(graph_payload) != {"id", "mission_id", "project_id", "tasks", "max_parallelism", "max_tasks", "max_dependencies_per_task"}:
            raise ValueError("active plan snapshot task graph is malformed")
        tasks = []
        for item in graph_payload["tasks"]:
            if not isinstance(item, dict) or set(item) != {"id", "mission_id", "project_id", "title", "description", "acceptance_criteria", "depends_on", "status"}:
                raise ValueError("active plan snapshot task is malformed")
            tasks.append(Task(
                id=item["id"], mission_id=item["mission_id"], project_id=item["project_id"],
                title=item["title"], description=item["description"],
                acceptance_criteria=tuple(item["acceptance_criteria"]),
                depends_on=tuple(item["depends_on"]), status=TaskStatus(item["status"]),
            ))
        graph = TaskGraph.from_tasks(
            graph_id=graph_payload["id"], mission_id=graph_payload["mission_id"],
            project_id=graph_payload["project_id"], tasks=tuple(tasks),
            max_parallelism=graph_payload["max_parallelism"], max_tasks=graph_payload["max_tasks"],
            max_dependencies_per_task=graph_payload["max_dependencies_per_task"],
        )
        phases = tuple(ProjectPhase(id=p["id"], order=p["order"], batch_ids=tuple(p["batch_ids"])) for p in payload["phases"])
        batches = tuple(ProjectBatch(id=b["id"], phase_id=b["phase_id"], order=b["order"], task_ids=tuple(b["task_ids"])) for b in payload["batches"])
        return ProjectExecutionModel(
            plan_id=payload["plan_id"], project_id=payload["project_id"],
            task_graph=graph, phases=phases, batches=batches,
        )

    @staticmethod
    def _encode_operation_binding(binding: ProjectExecutableOperationBinding) -> dict[str, Any]:
        return {
            "plan_id": binding.plan_id,
            "project_id": binding.project_id,
            "workspace_id": binding.workspace_id,
            "operations": [
                {
                    "task_id": operation.task_id,
                    "project_id": operation.project_id,
                    "workspace_id": operation.workspace_id,
                    "kind": operation.kind.value,
                    "action_request": (
                        None
                        if operation.action_request is None
                        else {
                            "name": operation.action_request.name,
                            "parameters": dict(operation.action_request.parameters),
                        }
                    ),
                }
                for operation in binding.operations
            ],
        }

    @staticmethod
    def _decode_operation_binding(payload: Any) -> ProjectExecutableOperationBinding:
        if not isinstance(payload, dict) or set(payload) != {"plan_id", "project_id", "workspace_id", "operations"}:
            raise ValueError("active operation binding is malformed")
        operations = []
        for item in payload["operations"]:
            if not isinstance(item, dict) or set(item) != {"task_id", "project_id", "workspace_id", "kind", "action_request"}:
                raise ValueError("active operation is malformed")
            request_payload = item["action_request"]
            request = None
            if request_payload is not None:
                if not isinstance(request_payload, dict) or set(request_payload) != {"name", "parameters"}:
                    raise ValueError("active operation action request is malformed")
                request = ActionRequest(name=request_payload["name"], parameters=request_payload["parameters"])
            operations.append(ProjectExecutableOperation(
                task_id=item["task_id"],
                project_id=item["project_id"],
                workspace_id=item["workspace_id"],
                kind=ProjectExecutableOperationKind(item["kind"]),
                action_request=request,
            ))
        return ProjectExecutableOperationBinding(
            plan_id=payload["plan_id"],
            project_id=payload["project_id"],
            workspace_id=payload["workspace_id"],
            operations=tuple(operations),
        )

    @staticmethod
    def _decode_task(payload: Any) -> ProjectTaskExecutionState:
        if not isinstance(payload, dict):
            raise ValueError("task execution record must be an object")
        if set(payload) != {
            "task_id", "status", "attempt_count", "last_error",
            "verification_status", "verification_reason",
        }:
            raise ValueError("task execution record is malformed")
        return ProjectTaskExecutionState(
            task_id=payload["task_id"],
            status=TaskStatus(payload["status"]),
            attempt_count=payload["attempt_count"],
            last_error=payload["last_error"],
            verification_status=ProjectExecutionVerificationStatus(payload["verification_status"]),
            verification_reason=payload["verification_reason"],
        )

    @classmethod
    def _decode_state(cls, payload: Any) -> ProjectExecutionState:
        if not isinstance(payload, dict):
            raise ValueError("execution state must be an object")
        required = {
            "project_id", "workspace_id", "plan_id", "status",
            "current_phase_id", "current_batch_id", "active_task_id",
            "tasks", "verification_status", "verification_reason",
            "recovery_attempts", "replan_attempts",
        }
        payload_keys = set(payload)
        identity_keys = {"plan_revision_id", "execution_lineage_id"}
        project_revision_keys = {"project_version", "project_revision_id"}
        revision_key = "active_revision"
        allowed_legacy = (
            required,
            required | {"plan_revision_id"},
            required | identity_keys,
            required | {revision_key},
            required | identity_keys | {revision_key},
        )
        base_keys = payload_keys - project_revision_keys
        if base_keys not in allowed_legacy:
            raise ValueError("execution state is malformed")
        if "plan_revision_id" in base_keys:
            plan_revision_id = payload["plan_revision_id"]
        else:
            plan_revision_id = None
        if "execution_lineage_id" in base_keys:
            execution_lineage_id = payload["execution_lineage_id"]
        else:
            execution_lineage_id = None

        if project_revision_keys <= payload_keys:
            project_version = payload["project_version"]
            project_revision_id = payload["project_revision_id"]
        elif not (project_revision_keys & payload_keys):
            project_version = None
            project_revision_id = None
        else:
            raise ValueError("execution state project revision binding is malformed")

        replan_attempts = payload["replan_attempts"]
        if not isinstance(replan_attempts, int) or isinstance(replan_attempts, bool):
            raise ValueError("execution_state.replan_attempts must be an integer")
        active_revision = None
        if replan_attempts > 0:
            if base_keys != required | identity_keys | {revision_key}:
                raise ValueError(
                    "revised execution state requires explicit revision and active lineage metadata"
                )
            if not isinstance(plan_revision_id, str) or not plan_revision_id.strip():
                raise ValueError("revised execution state has invalid plan revision identity")
            if not isinstance(execution_lineage_id, str) or not execution_lineage_id.strip():
                raise ValueError("revised execution state has invalid execution lineage identity")
        if revision_key in payload:
            revision_payload = payload[revision_key]
            if revision_payload is None:
                active_revision = None
            elif not isinstance(revision_payload, dict):
                raise ValueError("execution state active revision must be an object")
            else:
                revision_keys = {
                    "revision_id", "project_id", "mission_id", "workspace_id",
                    "execution_lineage_id", "parent_revision_id", "parent_plan_id",
                    "plan_id", "revision_number", "triggering_task_id",
                    "triggering_request_id", "replan_attempt",
                }
                if set(revision_payload) != revision_keys:
                    raise ValueError("execution state active revision is malformed")
                from agent.domain.project_plan_revision import ProjectPlanRevision
                active_revision = ProjectPlanRevision(
                    revision_id=revision_payload["revision_id"],
                    project_id=revision_payload["project_id"],
                    mission_id=revision_payload["mission_id"],
                    workspace_id=revision_payload["workspace_id"],
                    execution_lineage_id=revision_payload["execution_lineage_id"],
                    parent_revision_id=revision_payload["parent_revision_id"],
                    parent_plan_id=revision_payload["parent_plan_id"],
                    plan_id=revision_payload["plan_id"],
                    revision_number=revision_payload["revision_number"],
                    triggering_task_id=revision_payload["triggering_task_id"],
                    triggering_request_id=revision_payload["triggering_request_id"],
                    replan_attempt=revision_payload["replan_attempt"],
                )
        return ProjectExecutionState(
            project_id=payload["project_id"],
            workspace_id=payload["workspace_id"],
            plan_id=payload["plan_id"],
            status=ProjectExecutionStatus(payload["status"]),
            current_phase_id=payload["current_phase_id"],
            current_batch_id=payload["current_batch_id"],
            active_task_id=payload["active_task_id"],
            tasks=tuple(cls._decode_task(item) for item in payload["tasks"]),
            verification_status=ProjectExecutionVerificationStatus(payload["verification_status"]),
            verification_reason=payload["verification_reason"],
            recovery_attempts=payload["recovery_attempts"],
            replan_attempts=payload["replan_attempts"],
            plan_revision_id=plan_revision_id,
            execution_lineage_id=execution_lineage_id,
            active_revision=active_revision,
            project_version=project_version,
            project_revision_id=project_revision_id,
        )

    @staticmethod
    def _remove_path_if_exists(path: Path) -> None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    @staticmethod
    def _atomic_replace_path(path: Path, encoded: bytes) -> None:
        fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            ProjectExecutionStateStore._fsync_directory(path.parent)
        except OSError as exc:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise ProjectExecutionStatePersistenceError("pending revision activation replacement failed") from exc

    @staticmethod
    def _fsync_directory(directory: Path) -> None:
        try:
            directory_fd = os.open(directory, os.O_RDONLY)
        except OSError:
            return
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    def _atomic_replace(self, encoded: bytes) -> None:
        fd, temporary = tempfile.mkstemp(prefix=f".{self._path.name}.", dir=self._path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self._path)
            self._fsync_directory(self._path.parent)
        except OSError as exc:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise ProjectExecutionStatePersistenceError("execution state replacement failed") from exc
