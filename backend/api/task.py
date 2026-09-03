from fastapi import APIRouter
from pydantic import BaseModel

from agent.task_runner import TaskRunner
from agent.filesystem import FileSystemManager
from api.workspace import workspace_manager, filesystem


router = APIRouter(
    prefix="/api/v1/task",
    tags=["task"],
)


runner = TaskRunner(
    workspace_manager=workspace_manager,
    filesystem_manager=filesystem,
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
