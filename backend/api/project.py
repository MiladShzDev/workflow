from fastapi import APIRouter
from core.agent_container import container


router = APIRouter(prefix="/api/v1/project", tags=["project"])
project_manager = container.project_manager


@router.get("")
async def list_projects():
    project_ids = project_manager.list_projects()
    projects = []
    for project_id in project_ids:
        project = project_manager.get_project(project_id)
        metadata = project.get("project", {}) if isinstance(project, dict) else {}
        projects.append({
            "id": project_id,
            "name": metadata.get("name"),
            "workspace_id": metadata.get("workspace_id"),
            "mission_id": metadata.get("mission_id"),
            "objective": metadata.get("objective"),
            "workspace_path": metadata.get("workspace_path"),
            "lifecycle_status": (metadata.get("control_plane") or {}).get("lifecycle_status"),
            "updated_at": project.get("updated_at") if isinstance(project, dict) else None,
        })
    return {"success": True, "count": len(projects), "projects": projects}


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
    return {
        "success": True,
        "project_id": project_id,
        "project": project,
        "plan": control_plane,
        "task_graph": task_graph,
        "tasks": task_graph.get("tasks", []),
        "lifecycle": {
            "status": control_plane.get("lifecycle_status", "unknown"),
        },
        "verification": control_plane.get("verification"),
        "provider_history": control_plane.get("provider_history", []),
        "decisions": control_plane.get("routing_requirements", []),
        "activity": control_plane.get("history", []),
    }


@router.post("/{project_id}/resume")
async def resume_project(project_id: str):
    # Reuse the TaskRunner instance and its existing ProjectExecutionApplication.
    from api.task import runner

    return runner.resume_project(project_id)
