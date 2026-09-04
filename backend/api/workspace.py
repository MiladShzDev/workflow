from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.agent_container import container


router = APIRouter(
    prefix="/api/v1/workspace",
    tags=["workspace"],
)


workspace_manager = container.workspace_manager
filesystem = container.filesystem


class WorkspaceRequest(BaseModel):
    path: str


class FileReadRequest(BaseModel):
    path: str


class FileWriteRequest(BaseModel):
    path: str
    content: str


class FileSearchRequest(BaseModel):
    query: str
    path: str = "."
    search_content: bool = True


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

    except (
        ValueError,
        FileNotFoundError,
        NotADirectoryError,
    ) as exc:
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

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Directory not found",
        )

    except NotADirectoryError:
        raise HTTPException(
            status_code=400,
            detail="Path is not a directory",
        )

    except ValueError:
        raise HTTPException(
            status_code=403,
            detail="Path is outside workspace",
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


@router.post("/search")
async def search_workspace(request: FileSearchRequest):
    try:
        results = filesystem.search(
            query=request.query,
            relative_path=request.path,
            search_content=request.search_content,
        )

    except RuntimeError:
        raise HTTPException(
            status_code=409,
            detail="Workspace is not configured",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Search path not found",
        )

    except NotADirectoryError:
        raise HTTPException(
            status_code=400,
            detail="Search path is not a directory",
        )

    return {
        "query": request.query,
        "path": request.path,
        "search_content": request.search_content,
        "count": len(results),
        "results": results,
    }