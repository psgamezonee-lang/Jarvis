"""Chat API routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationResponse,
    ConversationUpdate,
    MessageCreate,
    MessageResponse,
    StreamMessageRequest,
)
from app.services.chat import ChatService


router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    request: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.create_conversation(
        user=current_user,
        title=request.title,
        system_prompt=request.system_prompt,
        model=request.model,
    )
    return ConversationResponse.model_validate(conversation)


@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    include_archived: bool = Query(False),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's conversations."""
    chat_service = ChatService(db)
    conversations = await chat_service.list_conversations(
        user=current_user,
        include_archived=include_archived,
        limit=limit,
        offset=offset,
    )
    return [ConversationResponse.model_validate(c) for c in conversations]


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a conversation with messages."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(conversation_id, current_user)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationResponse.model_validate(conversation)


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    request: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Update conversation settings."""
    chat_service = ChatService(db)
    conversation = await chat_service.update_conversation(
        conversation_id,
        current_user,
        **request.model_dump(exclude_unset=True),
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationResponse.model_validate(conversation)


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation."""
    chat_service = ChatService(db)
    success = await chat_service.delete_conversation(conversation_id, current_user)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"message": "Conversation deleted"}


@router.post("/conversations/{conversation_id}/archive")
async def archive_conversation(
    conversation_id: UUID,
    archive: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Archive/unarchive a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.archive_conversation(conversation_id, current_user, archive)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"message": f"Conversation {'archived' if archive else 'unarchived'}"}


@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: UUID,
    request: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message and get AI response."""
    chat_service = ChatService(db)
    message = await chat_service.send_message(
        conversation_id=conversation_id,
        user=current_user,
        content=request.content,
        role=request.role,
        metadata=request.metadata,
    )
    return MessageResponse.model_validate(message)


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: UUID,
    request: StreamMessageRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Stream AI response (Server-Sent Events)."""
    from fastapi.responses import StreamingResponse

    chat_service = ChatService(db)

    async def event_generator():
        try:
            async for chunk in chat_service.stream_message(
                conversation_id=conversation_id,
                user=current_user,
                content=request.content,
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.websocket("/ws/{conversation_id}")
async def websocket_chat(
    websocket: WebSocket,
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """WebSocket endpoint for real-time chat."""
    await websocket.accept()

    # Get token from query params
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    # Validate token and get user
    from app.core.security import decode_token
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        result = await db.execute(
            __import__("sqlalchemy").select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            await websocket.close(code=4002, reason="Invalid user")
            return
    except Exception:
        await websocket.close(code=4003, reason="Invalid token")
        return

    chat_service = ChatService(db)

    try:
        while True:
            # Receive message
            data = await websocket.receive_json()
            content = data.get("content")
            if not content:
                continue

            # Stream response
            async for chunk in chat_service.stream_message(
                conversation_id=conversation_id,
                user=user,
                content=content,
            ):
                await websocket.send_text(chunk)

            await websocket.send_text("[DONE]")

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_text(f"[ERROR] {str(e)}")
    finally:
        await websocket.close()