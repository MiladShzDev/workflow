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
    return {
        "success": True,
        "project_id": project_id,
        "project": project,
    }
