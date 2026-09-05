from fastapi import APIRouter

from core.agent_container import container
from agent.task_runner import TaskRunner


router = APIRouter()


runner = TaskRunner(
    workspace_manager=container.workspace_manager,
    orchestrator=container.orchestrator,
    planner=container.planner,
)


@router.post("/task")
async def create_task(payload: dict):
    task = payload.get("task", "")

    return await runner.run(task)


@router.get("/task/history")
async def get_task_history():
    return runner.get_history()