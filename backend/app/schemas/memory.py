"""Memory schemas."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime


class MemoryStoreRequest(BaseModel):
    """Store memory request."""
    content: str
    memory_type: str = Field(default="fact", pattern="^(fact|preference|event|skill|contact|other)$")
    importance: float = Field(default=0.5, ge=0, le=1)
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class MemoryRecallRequest(BaseModel):
    """Recall memory request."""
    query: str
    memory_type: Optional[str] = None
    limit: int = Field(default=10, le=50)
    min_importance: float = Field(default=0.0, ge=0, le=1)


class MemoryResponse(BaseModel):
    """Memory response."""
    id: UUID
    content: str
    memory_type: str
    importance: float
    similarity: Optional[float] = None
    tags: List[str]
    metadata: Dict[str, Any]
    created_at: datetime
    source: str


class MemoryListResponse(BaseModel):
    """Memory list response."""
    memories: List[MemoryResponse]
    count: int


class MemoryStatsResponse(BaseModel):
    """Memory stats response."""
    total_memories: int
    by_type: Dict[str, int]
    recent_week: int