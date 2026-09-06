from fastapi import APIRouter

from core.agent_container import container
from agent.task_runner import TaskRunner


router = APIRouter(
    prefix="/api/v1",
)


runner = TaskRunner(
    workspace_manager=container.workspace_manager,
    orchestrator=container.orchestrator,
    planner=container.planner,
    request_worker=container.request_worker,
)


@router.post("/task")
async def create_task(payload: dict):
    task = payload.get("task", "")

    return await runner.run(task)


@router.get("/task")
async def get_task_history():
    return {
        "tasks": runner.get_history(),
    }