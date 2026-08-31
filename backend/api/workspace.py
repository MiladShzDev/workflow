from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


router = APIRouter(prefix="/api/v1/workspace", tags=["workspace"])

workspace_manager = WorkspaceManager()
filesystem = FileSystemManager(workspace_manager)


class WorkspaceRequest(BaseModel):
    path: str


class FileReadRequest(BaseModel):
    path: str


@router.get("")
async def get_workspace():
    workspace = workspace_manager.get_workspace()

    return {
        "configured": workspace is not None,
        "workspace": str(workspace) if workspace else None,
    }


@router.post("")
async def set_workspace(request: WorkspaceRequest):
    try:
        workspace = workspace_manager.set_workspace(request.path)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    return {
        "success": True,
        "workspace": str(workspace),
    }


@router.get("/scan")
async def scan_workspace():
    try:
        entries = filesystem.scan()
    except RuntimeError:
        raise HTTPException(
            status_code=409,
            detail="Workspace is not configured",
        )

    return {
        "workspace": str(workspace_manager.get_workspace()),
        "count": len(entries),
        "entries": entries,
    }


@router.post("/file/read")
async def read_file(request: FileReadRequest):
    try:
        return filesystem.read_file(request.path)
    except RuntimeError:
        raise HTTPException(
            status_code=409,
            detail="Workspace is not configured",
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="File not found",
        )
    except IsADirectoryError:
        raise HTTPException(
            status_code=400,
            detail="Path is a directory",
        )
    except ValueError:
        raise HTTPException(
            status_code=403,
            detail="Path is outside workspace",
        )
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File is not valid UTF-8 text",
        )


class FileWriteRequest(BaseModel):
    path: str
    content: str


@router.post("/file/write")
async def write_workspace_file(request: FileWriteRequest):

    try:
        filesystem.write_text(
            request.path,
            request.content,
        )
    except RuntimeError:
        raise HTTPException(
            status_code=409,
            detail="Workspace is not configured",
        )
    except IsADirectoryError:
        raise HTTPException(
            status_code=400,
            detail="Path is a directory",
        )
    except ValueError:
        raise HTTPException(
            status_code=403,
            detail="Path is outside workspace",
        )

    return {
        "success": True,
        "path": request.path,
    }
