from fastapi import APIRouter

from agent.core.request_metrics import request_metrics


router = APIRouter(
    prefix="/api/v1/metrics",
    tags=["metrics"],
)


@router.get("/requests")
async def get_request_metrics():
    return {
        "success": True,
        "metrics": request_metrics.snapshot(),
    }
