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
    task = payload.get("task", "")
    provider_name = payload.get("provider_name")

    return await runner.run(
        task,
        provider_name=provider_name,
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
async def get_task_history():
    tasks = runner.get_history()

    return {
        "count": len(tasks),
        "tasks": [
            {
                "id": index + 1,
                "task": task.get("task", ""),
                "status": task.get("status", "unknown"),
                "message": task.get("message", ""),
                "created_at": task.get(
                    "created_at",
                    task.get("time"),
                ),
            }
            for index, task in enumerate(tasks)
        ],
    }
