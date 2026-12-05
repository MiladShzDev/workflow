"""Conversation lifecycle and transcript API."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from agent.storage.conversation_store import ConversationStore

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])
store = ConversationStore()


class CreateConversationRequest(BaseModel):
    title: str = Field(default="New Chat", min_length=1, max_length=200)


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ArchiveConversationRequest(BaseModel):
    archived: bool


class AppendMessageRequest(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=100_000)
    status: str = "complete"
    request_id: str | None = Field(default=None, max_length=256)


class ContextRequest(BaseModel):
    max_chars: int = Field(default=24_000, ge=1, le=100_000)


@router.post("")
async def create_conversation(payload: CreateConversationRequest):
    try:
        return {"success": True, "conversation": store.create(payload.title)}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}


@router.get("")
async def list_conversations(include_archived: bool = False, limit: int = 50, offset: int = 0):
    try:
        return {"success": True, "conversations": store.list(include_archived=include_archived, limit=limit, offset=offset)}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}


@router.get("/{conversation_id}")
async def get_conversation(conversation_id: str):
    try:
        conversation = store.get(conversation_id)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if conversation is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    # Transcript is returned only when explicitly opening a conversation.
    try:
        record = store.get_transcript(conversation_id)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    return {"success": True, "conversation": record}


@router.patch("/{conversation_id}")
async def rename_conversation(conversation_id: str, payload: RenameConversationRequest):
    try:
        conversation = store.rename(conversation_id, payload.title)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if conversation is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    return {"success": True, "conversation": conversation}


@router.post("/{conversation_id}/archive")
async def archive_conversation(conversation_id: str, payload: ArchiveConversationRequest):
    try:
        conversation = store.set_archived(conversation_id, payload.archived)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if conversation is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    return {"success": True, "conversation": conversation}


def _delete_answer_images(conversation_id: str) -> None:
    """Remove locally stored Provider-answer images owned by a deleted conversation."""
    try:
        from agent.inference.answer_image_store import get_shared_answer_image_store

        get_shared_answer_image_store().delete_conversation(conversation_id)
    except Exception:
        import logging

        logging.getLogger(__name__).warning("answer image cleanup failed", exc_info=True)


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    try:
        deleted = store.delete(conversation_id)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if deleted:
        _delete_answer_images(conversation_id)
    return {"success": deleted, "status": "deleted" if deleted else "not_found"}


@router.post("/{conversation_id}/messages")
async def append_message(conversation_id: str, payload: AppendMessageRequest):
    try:
        result = store.append_message(conversation_id, payload.role, payload.content, status=payload.status, request_id=payload.request_id)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if result is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    return {"success": True, "conversation": result}


@router.post("/{conversation_id}/messages/{message_id}/truncate")
async def truncate_conversation_from_message(conversation_id: str, message_id: str):
    try:
        conversation = store.truncate_from_user_message(conversation_id, message_id)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if conversation is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    return {"success": True, "conversation": conversation}


@router.post("/{conversation_id}/context")
async def get_context(conversation_id: str, payload: ContextRequest):
    try:
        context = store.context(conversation_id, max_chars=payload.max_chars)
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    if context is None:
        return {"success": False, "status": "not_found", "conversation_id": conversation_id}
    return {"success": True, "context": context}
