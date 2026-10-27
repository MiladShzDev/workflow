from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

from agent.inference.runtime_bootstrap import build_runtime_registry

from api.events import router as events_router
from api.conversations import router as conversations_router
from api.metrics import router as metrics_router
from api.native_inference import router as native_inference_router
from api.runtime_setup import router as runtime_setup_router
from api.provider_definitions import router as provider_definitions_router
from api.provider_capability_profiles import router as provider_capability_profiles_router
from api.providers import router as providers_router
from api.project import router as project_router
from api.task import reconcile_terminal_conversation_turns, router as task_router
from api.workspace import router as workspace_router

app = FastAPI(
    title="MyAgent",
    version="0.1.0",
)

# Resolve only already-installed runtimes. Startup must never download or install
# runtime artifacts; acquisition remains a separate explicit-consent workflow.
app.state.native_runtime_registry = build_runtime_registry()


@app.on_event("startup")
async def reconcile_recovered_task_conversations() -> None:
    """Repair terminal transcripts after durable Task recovery, without client polling."""
    reconcile_terminal_conversation_turns()


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: str


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        service="myagent-agent",
        timestamp=datetime.now().isoformat(),
    )


@app.get("/api/v1/info")
async def info():
    return {
        "name": "MyAgent",
        "version": "0.1.0",
        "platform": "macOS",
        "agent": "ready",
    }


app.include_router(task_router)
app.include_router(conversations_router)
app.include_router(workspace_router)
app.include_router(providers_router)
app.include_router(project_router)
app.include_router(provider_definitions_router)
app.include_router(provider_capability_profiles_router)
app.include_router(events_router)
app.include_router(metrics_router)
app.include_router(native_inference_router)
app.include_router(runtime_setup_router)
