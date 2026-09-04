from fastapi import APIRouter
from pydantic import BaseModel

from agent.task_runner import TaskRunner
from core.agent_container import container


router = APIRouter(
    prefix="/api/v1/task",
    tags=["task"],
)


runner = TaskRunner(
    workspace_manager=container.workspace_manager,
    action_executor=container.action_executor,
    planner=container.planner,
)


class TaskRequest(BaseModel):
    task: str


@router.post("")
async def create_task(
    request: TaskRequest,
):
    return await runner.run(
        request.task,
    )


@router.get("")
async def list_tasks():
    return {
        "tasks": runner.get_history()
    }
