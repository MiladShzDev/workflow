from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.agent_container import container
from agent.filesystem import WorkspacePublicationConflictError


router = APIRouter(prefix="/api/v1/workspace", tags=["workspace"])
workspace_manager = container.workspace_manager
filesystem = container.filesystem


class WorkspaceRequest(BaseModel):
    path: str


class FileReadRequest(BaseModel):
    path: str


class FileWriteRequest(BaseModel):
    path: str
    content: str


class FileCreateRequest(BaseModel):
    path: str
    content: str


class FileSearchRequest(BaseModel):
    query: str
    path: str = "."
    search_content: bool = True


class WorkspacePathRequest(BaseModel):
    path: str


class WorkspaceMoveRequest(BaseModel):
    source: str
    destination: str


@router.get("")
async def get_workspace():
    workspace = workspace_manager.get_workspace()
    default_workspace = workspace_manager.get_default_workspace()
    return {
        "configured": workspace is not None,
        "workspace": str(workspace) if workspace else None,
        "active_workspace": str(workspace) if workspace else None,
        "default_workspace": str(default_workspace),
    }


@router.post("")
async def set_workspace(request: WorkspaceRequest):
    try:
        workspace = workspace_manager.set_workspace(request.path)
    except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"success": True, "workspace": str(workspace)}


@router.put("/default")
async def set_default_workspace(request: WorkspaceRequest):
    try:
        workspace = workspace_manager.set_default_workspace(request.path)
    except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"success": True, "default_workspace": str(workspace)}


@router.get("/scan")
async def scan_workspace(path: str = "."):
    try:
        entries = filesystem.scan(path)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Directory not found")
    except NotADirectoryError:
        raise HTTPException(status_code=400, detail="Path is not a directory")
    except ValueError:
        raise HTTPException(status_code=403, detail="Path is outside workspace")
    return {"workspace": str(workspace_manager.get_workspace()), "count": len(entries), "files": entries}


@router.post("/file/read")
async def read_file(request: FileReadRequest):
    try:
        return filesystem.read_file(request.path)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    except IsADirectoryError:
        raise HTTPException(status_code=400, detail="Path is a directory")
    except ValueError:
        raise HTTPException(status_code=403, detail="Path is outside workspace")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File is not valid UTF-8 text")


@router.post("/file/create")
async def create_workspace_file(request: FileCreateRequest):
    try:
        filesystem.create_file(request.path, request.content)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except WorkspacePublicationConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail={"error_code": exc.code, "message": str(exc)},
        )
    except FileExistsError:
        raise HTTPException(status_code=409, detail="Path already exists")
    except (IsADirectoryError, NotADirectoryError):
        raise HTTPException(status_code=400, detail="Invalid file path")
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return {"success": True, "path": request.path}


@router.post("/file/write")
async def write_workspace_file(request: FileWriteRequest):
    try:
        filesystem.write_text(request.path, request.content)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except WorkspacePublicationConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail={"error_code": exc.code, "message": str(exc)},
        )
    except IsADirectoryError:
        raise HTTPException(status_code=400, detail="Path is a directory")
    except ValueError:
        raise HTTPException(status_code=403, detail="Path is outside workspace")
    return {"success": True, "path": request.path}


@router.post("/directory/create")
async def create_directory(request: WorkspacePathRequest):
    try:
        filesystem.create_directory(request.path)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except FileExistsError:
        raise HTTPException(status_code=409, detail="Path already exists")
    except NotADirectoryError:
        raise HTTPException(status_code=400, detail="Parent path is not a directory")
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return {"success": True, "path": request.path}


@router.post("/delete")
async def delete_workspace_entry(request: WorkspacePathRequest):
    try:
        entries = filesystem.scan(request.path)
        filesystem.delete_directory(request.path) if entries is not None else None
    except NotADirectoryError:
        try:
            filesystem.delete_file(request.path)
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Path not found")
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Path not found")
    except OSError as exc:
        if getattr(exc, "errno", None) == 39:
            raise HTTPException(status_code=409, detail="Directory is not empty")
        raise
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return {"success": True, "path": request.path}


@router.post("/move")
async def move_workspace_entry(request: WorkspaceMoveRequest):
    try:
        filesystem.move_file(request.source, request.destination)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Source or parent path not found")
    except FileExistsError:
        raise HTTPException(status_code=409, detail="Destination already exists")
    except IsADirectoryError:
        raise HTTPException(status_code=400, detail="Invalid directory operation")
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return {"success": True, "source": request.source, "destination": request.destination}


@router.post("/search")
async def search_workspace(request: FileSearchRequest):
    try:
        results = filesystem.search(query=request.query, relative_path=request.path, search_content=request.search_content)
    except RuntimeError:
        raise HTTPException(status_code=409, detail="Workspace is not configured")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Search path not found")
    except NotADirectoryError:
        raise HTTPException(status_code=400, detail="Search path is not a directory")
    return {"query": request.query, "path": request.path, "search_content": request.search_content, "count": len(results), "results": results}
