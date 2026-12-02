import logging

from fastapi import APIRouter
from core.agent_container import container
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


_logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/v1/project", tags=["project"])
project_manager = container.project_manager


@router.get("")
async def list_projects():
    project_ids = project_manager.list_projects()
    projects = []
    errors = []
    for project_id in project_ids:
        try:
            project = project_manager.get_project(project_id)
            if not isinstance(project, dict):
                raise ValueError("project record must be a JSON object")
            metadata = project.get("project", {})
            if not isinstance(metadata, dict):
                raise ValueError("project metadata must be an object")
            control_plane = metadata.get("control_plane")
            if not isinstance(control_plane, dict):
                control_plane = {}
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            # One damaged/legacy JSON record must not make every valid Project
            # invisible to Desktop. Keep the failure observable and fail closed
            # for that record rather than fabricating empty metadata.
            _logger.exception(
                "PROJECT_LIST_ENTRY_UNREADABLE project_id=%s",
                project_id,
            )
            errors.append({
                "project_id": project_id,
                "code": "project_record_unreadable",
                "reason": type(exc).__name__,
            })
            continue

        projects.append({
            "id": project_id,
            "name": metadata.get("name"),
            "workspace_id": metadata.get("workspace_id"),
            "mission_id": metadata.get("mission_id"),
            "objective": metadata.get("objective"),
            "workspace_path": metadata.get("workspace_path"),
            "lifecycle_status": control_plane.get("lifecycle_status"),
            "updated_at": project.get("updated_at"),
        })
    return {
        "success": True,
        "count": len(projects),
        "projects": projects,
        "errors": errors,
    }


@router.get("/{project_id}")
async def get_project(project_id: str):
    try:
        if not project_manager.exists(project_id):
            return {
                "success": False,
                "status": "not_found",
                "project_id": project_id,
                "message": "Project not found",
            }

        project = project_manager.get_project(project_id)
    except ValueError as exc:
        return {
            "success": False,
            "status": "invalid_request",
            "project_id": project_id,
            "message": str(exc),
        }
    metadata = project.get("project", {}) if isinstance(project, dict) else {}
    control_plane = metadata.get("control_plane") if isinstance(metadata, dict) else None
    control_plane = control_plane if isinstance(control_plane, dict) else {}
    task_graph = control_plane.get("task_graph")
    task_graph = task_graph if isinstance(task_graph, dict) else {}
    execution_state = None
    execution_state_error = None
    execution_tasks = {}
    workspace_id = metadata.get("workspace_id") if isinstance(metadata, dict) else None
    if isinstance(workspace_id, str) and workspace_id.strip():
        try:
            workspace = container.workspace_manager.get_project_workspace(project_id, workspace_id)
            stored_state = ProjectExecutionStateStore(workspace).load()
            if stored_state is not None:
                execution_state = {
                    "status": stored_state.status.value,
                    "current_phase_id": stored_state.current_phase_id,
                    "current_batch_id": stored_state.current_batch_id,
                    "active_task_id": stored_state.active_task_id,
                    "verification_status": stored_state.verification_status.value,
                    "verification_reason": stored_state.verification_reason,
                    "recovery_attempts": stored_state.recovery_attempts,
                    "replan_attempts": stored_state.replan_attempts,
                    "tasks": [
                        {
                            "task_id": item.task_id,
                            "status": item.status.value,
                            "attempt_count": item.attempt_count,
                            "last_error": item.last_error,
                            "verification_status": item.verification_status.value,
                            "verification_reason": item.verification_reason,
                        }
                        for item in stored_state.tasks
                    ],
                }
                execution_tasks = {
                    item["task_id"]: item for item in execution_state["tasks"]
                }
        except FileNotFoundError:
            execution_state_error = {
                "code": "project_workspace_unavailable",
                "reason": "FileNotFoundError",
            }
        except OSError as exc:
            _logger.warning(
                "PROJECT_EXECUTION_STATE_READ_FAILED project_id=%s reason=%s",
                project_id,
                type(exc).__name__,
            )
            execution_state_error = {
                "code": "execution_state_unreadable",
                "reason": type(exc).__name__,
            }
        except (TypeError, ValueError) as exc:
            _logger.warning(
                "PROJECT_EXECUTION_STATE_INVALID project_id=%s reason=%s",
                project_id,
                type(exc).__name__,
            )
            execution_state_error = {
                "code": "execution_state_invalid",
                "reason": type(exc).__name__,
            }

    tasks = []
    for task in task_graph.get("tasks", []):
        if not isinstance(task, dict):
            continue
        current = execution_tasks.get(task.get("id"), {})
        tasks.append({
            **task,
            "status": current.get("status", task.get("status", "pending")),
            "attempt_count": current.get("attempt_count", 0),
            "last_error": current.get("last_error"),
            "verification_status": current.get("verification_status", "not_run"),
        })
    return {
        "success": True,
        "project_id": project_id,
        "project": project,
        "plan": control_plane or None,
        "task_graph": task_graph or None,
        "tasks": tasks,
        "execution": execution_state,
        "execution_state_error": execution_state_error,
        "lifecycle": (
            {"status": control_plane.get("lifecycle_status", "unknown")}
            if control_plane else None
        ),
        "verification": (
            {
                "status": execution_state.get("verification_status"),
                "reason": execution_state.get("verification_reason"),
            }
            if execution_state is not None else None
        ),
        "provider_history": control_plane.get("provider_history", []),
        "decisions": control_plane.get("routing_decisions", []),
        "activity": control_plane.get("history", []),
    }


@router.put("/{project_id}")
async def update_project(project_id: str, payload: dict):
    """Update editable metadata only; filesystem content is never changed."""
    if not isinstance(payload, dict):
        return {"success": False, "status": "invalid_request", "message": "Request body must be an object"}
    try:
        project = project_manager.update_project(project_id, payload)
    except FileNotFoundError:
        return {"success": False, "status": "not_found", "project_id": project_id, "message": "Project not found"}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "project_id": project_id, "message": str(exc)}
    metadata = project.get("project", {})
    return {
        "success": True,
        "project_id": project_id,
        "project": project,
        "editable_fields": {"name": metadata.get("name"), "objective": metadata.get("objective")},
        "message": "Project metadata updated; workspace files were not changed.",
    }


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete the canonical JSON record only; never recursively delete workspace files."""
    try:
        deleted = container.execution_engine.delete_project_context(
            project_id,
            project_manager,
        )
        if not deleted:
            return {"success": False, "status": "not_found", "project_id": project_id, "message": "Project not found"}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "project_id": project_id, "message": str(exc)}
    return {
        "success": bool(deleted),
        "project_id": project_id,
        "deleted": bool(deleted),
        "workspace_files_deleted": False,
        "message": "Project record deleted; workspace files were preserved.",
    }


@router.post("/{project_id}/resume")
async def resume_project(project_id: str):
    # Reuse the TaskRunner instance and its existing ProjectExecutionApplication.
    from api.task import runner

    return runner.resume_project(project_id)
