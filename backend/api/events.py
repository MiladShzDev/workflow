from fastapi import APIRouter, WebSocket
from pydantic import BaseModel

from agent.events.event_manager import event_manager


router = APIRouter()


class EventRequest(BaseModel):
    type: str
    request_id: str
    provider: str
    data: dict = {}


@router.post("/api/v1/events/publish")
async def publish_event(
    event: EventRequest,
):
    await event_manager.publish(
        event.model_dump()
    )

    return {
        "success": True
    }


@router.websocket("/api/v1/events/{request_id}")
async def events_socket(
    websocket: WebSocket,
    request_id: str,
):
    await websocket.accept()

    queue = event_manager.subscribe(
        request_id
    )

    try:
        while True:
            event = await queue.get()

            await websocket.send_json(
                event
            )

    except Exception:
        pass

    finally:
        event_manager.unsubscribe(
            request_id,
            queue,
        )