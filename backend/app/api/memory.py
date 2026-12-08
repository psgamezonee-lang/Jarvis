"""Memory API routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.memory import (
    MemoryStoreRequest,
    MemoryRecallRequest,
    MemoryResponse,
    MemoryListResponse,
    MemoryStatsResponse,
)
from app.services.memory import MemoryService


router = APIRouter(prefix="/memory", tags=["Memory"])


@router.post("/store", response_model=MemoryResponse)
async def store_memory(
    request: MemoryStoreRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Store a new memory."""
    memory_service = MemoryService(db)
    memory = await memory_service.store_memory(
        user=current_user,
        content=request.content,
        memory_type=request.memory_type,
        importance=request.importance,
        tags=request.tags,
        metadata=request.metadata,
    )
    return MemoryResponse.model_validate(memory)


@router.get("/recall", response_model=MemoryListResponse)
async def recall_memories(
    query: str = Query(..., description="Search query"),
    memory_type: Optional[str] = Query(None, description="Filter by memory type"),
    limit: int = Query(10, le=50, description="Maximum results"),
    min_importance: float = Query(0.0, ge=0, le=1, description="Minimum importance"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Recall memories using vector similarity search."""
    memory_service = MemoryService(db)
    memories = await memory_service.recall_memories(
        user=current_user,
        query=query,
        memory_type=memory_type,
        limit=limit,
        min_importance=min_importance,
    )
    return {"memories": memories, "count": len(memories)}


@router.get("/recent", response_model=MemoryListResponse)
async def get_recent_memories(
    limit: int = Query(10, le=50),
    memory_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get most recent memories."""
    memory_service = MemoryService(db)
    memories = await memory_service.get_recent_memories(
        user=current_user,
        limit=limit,
        memory_type=memory_type,
    )
    return {"memories": memories, "count": len(memories)}


@router.get("/stats", response_model=MemoryStatsResponse)
async def get_memory_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get memory statistics for user."""
    memory_service = MemoryService(db)
    stats = await memory_service.get_memory_stats(current_user)
    return stats


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a memory (soft delete)."""
    memory_service = MemoryService(db)
    success = await memory_service.delete_memory(current_user, memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"message": "Memory deleted"}