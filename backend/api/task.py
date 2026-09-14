from fastapi import APIRouter

from core.agent_container import container
from agent.task_runner import TaskRunner


router = APIRouter(
    prefix="/api/v1",
)


runner = TaskRunner(
    workspace_manager=container.workspace_manager,
    orchestrator=container.orchestrator,
    planner=container.action_planner,
    request_worker=container.request_worker,
    context=container.project_context,
    request_manager=container.request_manager,
)


@router.post("/task")
async def create_task(
    payload: dict,
):
    task = payload.get("task")
    if not isinstance(task, str) or not task.strip():
        return {
            "success": False,
            "status": "invalid_request",
            "message": "task must be a non-empty string",
        }

    provider_name = payload.get("provider_name")
    provider_names = payload.get("provider_names")

    if provider_name is not None:
        if not isinstance(provider_name, str) or not provider_name.strip():
            return {
                "success": False,
                "status": "invalid_request",
                "message": "provider_name must be a non-empty string",
            }

    if provider_names is not None:
        if not isinstance(provider_names, list):
            return {
                "success": False,
                "status": "invalid_request",
                "message": "provider_names must be a list of strings",
            }

        if not provider_names or not all(
            isinstance(name, str) and name.strip()
            for name in provider_names
        ):
            return {
                "success": False,
                "status": "invalid_request",
                "message": "provider_names must be a non-empty list of strings",
            }

    if provider_name is not None and provider_names is not None:
        return {
            "success": False,
            "status": "invalid_request",
            "message": "provider_name and provider_names cannot be used together",
        }

    return await runner.run(
        task,
        provider_name=provider_name,
        provider_names=provider_names,
    )


@router.get("/task/{request_id}")
async def get_task_status(request_id: str):
    result = runner.get_status(request_id)
    if result is None:
        return {
            "success": False,
            "request_id": request_id,
            "status": "not_found",
            "message": "Task not found",
        }

    return {
        "success": True,
        "request": result,
    }


@router.post("/task/{request_id}/cancel")
async def cancel_task(request_id: str):
    result = runner.get_status(request_id)
    if result is None:
        return {
            "success": False,
            "request_id": request_id,
            "status": "not_found",
            "message": "Task not found",
        }

    if result["status"] in {"completed", "failed", "cancelled"}:
        return {
            "success": False,
            "request": result,
            "message": "Task is already in a terminal state",
        }

    cancelled = runner.cancel(request_id)
    updated = runner.get_status(request_id)
    return {
        "success": cancelled,
        "request": updated,
        "message": "Task cancelled" if cancelled else "Task could not be cancelled",
    }


@router.get("/task")
async def get_task_history(
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    try:
        tasks = runner.get_history(
            status=status,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        return {
            "success": False,
            "status": "invalid_request",
            "message": str(exc),
            "count": 0,
            "tasks": [],
        }

    return {
        "success": True,
        "count": len(tasks),
        "offset": offset,
        "limit": limit,
        "tasks": [
            {
                "id": task.get("request_id"),
                "task": task.get("prompt", ""),
                "status": task.get("status", "unknown"),
                "message": runner._message_for(task),
                "created_at": task.get("created_at"),
                "updated_at": task.get("updated_at"),
            }
            for task in tasks
        ],
    }
