"""Memory service for long-term memory with vector embeddings."""
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from uuid import UUID

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, and_

from app.core.config import settings
from app.models.conversation import Memory
from app.models.user import User


class MemoryService:
    """Service for managing long-term memories with vector search."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def store_memory(
        self,
        user: User,
        content: str,
        memory_type: str = "fact",
        importance: float = 0.5,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[UUID] = None,
    ) -> Memory:
        """Store a new memory with embedding."""
        # Generate embedding
        embedding = await self._generate_embedding(content)

        memory = Memory(
            user_id=user.id,
            conversation_id=conversation_id,
            content=content,
            memory_type=memory_type,
            importance=importance,
            embedding=embedding,
            metadata_=metadata or {},
            tags=tags or [],
            source="conversation" if conversation_id else "manual",
        )
        self.db.add(memory)
        await self.db.flush()
        return memory

    async def recall_memories(
        self,
        user: User,
        query: str,
        memory_type: Optional[str] = None,
        limit: int = 10,
        min_importance: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """Recall memories using vector similarity search."""
        # Generate query embedding
        query_embedding = await self._generate_embedding(query)

        # Build query
        stmt = select(Memory).where(
            Memory.user_id == user.id,
            Memory.is_active == True,
            Memory.importance >= min_importance,
        )

        if memory_type:
            stmt = stmt.where(Memory.memory_type == memory_type)

        # Get all memories for user
        result = await self.db.execute(stmt)
        memories = list(result.scalars().all())

        if not memories:
            return []

        # Calculate cosine similarity
        scored_memories = []
        for memory in memories:
            if memory.embedding:
                similarity = self._cosine_similarity(query_embedding, memory.embedding)
                scored_memories.append((similarity, memory))

        # Sort by similarity
        scored_memories.sort(key=lambda x: x[0], reverse=True)

        # Update access stats and return top results
        results = []
        for similarity, memory in scored_memories[:limit]:
            memory.last_accessed_at = datetime.now(timezone.utc)
            memory.access_count += 1

            results.append({
                "id": str(memory.id),
                "content": memory.content,
                "memory_type": memory.memory_type,
                "importance": memory.importance,
                "similarity": similarity,
                "tags": memory.tags,
                "metadata": memory.metadata_,
                "created_at": memory.created_at.isoformat(),
                "source": memory.source,
            })

        await self.db.flush()
        return results

    async def get_recent_memories(
        self,
        user: User,
        limit: int = 10,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get most recent memories."""
        stmt = select(Memory).where(
            Memory.user_id == user.id,
            Memory.is_active == True,
        )

        if memory_type:
            stmt = stmt.where(Memory.memory_type == memory_type)

        stmt = stmt.order_by(desc(Memory.created_at)).limit(limit)
        result = await self.db.execute(stmt)
        memories = list(result.scalars().all())

        return [
            {
                "id": str(m.id),
                "content": m.content,
                "memory_type": m.memory_type,
                "importance": m.importance,
                "tags": m.tags,
                "metadata": m.metadata_,
                "created_at": m.created_at.isoformat(),
                "source": m.source,
            }
            for m in memories
        ]

    async def get_memories_by_type(
        self,
        user: User,
        memory_type: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get all memories of a specific type."""
        return await self.get_recent_memories(user, limit, memory_type)

    async def update_memory(
        self,
        user: User,
        memory_id: UUID,
        **kwargs,
    ) -> Optional[Memory]:
        """Update a memory."""
        result = await self.db.execute(
            select(Memory).where(
                Memory.id == memory_id,
                Memory.user_id == user.id,
            )
        )
        memory = result.scalar_one_or_none()

        if not memory:
            return None

        for key, value in kwargs.items():
            if hasattr(memory, key):
                setattr(memory, key, value)

        # Regenerate embedding if content changed
        if "content" in kwargs:
            memory.embedding = await self._generate_embedding(kwargs["content"])

        memory.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return memory

    async def delete_memory(
        self,
        user: User,
        memory_id: UUID,
    ) -> bool:
        """Delete a memory (soft delete)."""
        result = await self.db.execute(
            select(Memory).where(
                Memory.id == memory_id,
                Memory.user_id == user.id,
            )
        )
        memory = result.scalar_one_or_none()

        if not memory:
            return False

        memory.is_active = False
        await self.db.flush()
        return True

    async def extract_memories(
        self,
        conversation: "Conversation",
        user_message: "Message",
        ai_message: "Message",
    ) -> List[Memory]:
        """Extract memories from conversation exchange."""
        # This would ideally use an LLM to extract structured memories
        # For now, use simple heuristics

        memories = []
        user_content = user_message.content.lower()
        ai_content = ai_message.content.lower()

        # Extract preferences
        preference_indicators = [
            "i like", "i prefer", "i love", "i hate", "i don't like",
            "my favorite", "i always", "i never", "i usually",
        ]

        for indicator in preference_indicators:
            if indicator in user_content:
                # Find the sentence containing the preference
                sentences = user_message.content.split(".")
                for sent in sentences:
                    if indicator in sent.lower():
                        memory = await self.store_memory(
                            user=conversation.user,
                            content=sent.strip(),
                            memory_type="preference",
                            importance=0.7,
                            tags=["preference", "auto-extracted"],
                            conversation_id=conversation.id,
                        )
                        memories.append(memory)
                        break

        # Extract facts (statements about the world)
        fact_indicators = [
            "my name is", "i am", "i work at", "i live in", "my birthday",
            "my phone", "my email", "my address", "i have", "i own",
        ]

        for indicator in fact_indicators:
            if indicator in user_content:
                sentences = user_message.content.split(".")
                for sent in sentences:
                    if indicator in sent.lower():
                        memory = await self.store_memory(
                            user=conversation.user,
                            content=sent.strip(),
                            memory_type="fact",
                            importance=0.8,
                            tags=["fact", "auto-extracted"],
                            conversation_id=conversation.id,
                        )
                        memories.append(memory)
                        break

        # Extract events
        event_indicators = [
            "meeting", "appointment", "call", "event", "party",
            "conference", "deadline", "due", "schedule",
        ]

        for indicator in event_indicators:
            if indicator in user_content or indicator in ai_content:
                # Look for time references
                import re
                time_pattern = r'\b(tomorrow|today|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{1,2}:\d{2}|\d{1,2}/\d{1,2})\b'
                if re.search(time_pattern, user_content, re.IGNORECASE):
                    memory = await self.store_memory(
                        user=conversation.user,
                        content=user_message.content,
                        memory_type="event",
                        importance=0.6,
                        tags=["event", "auto-extracted"],
                        conversation_id=conversation.id,
                    )
                    memories.append(memory)
                    break

        return memories

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text."""
        # Try OpenAI first
        if settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                response = await client.embeddings.create(
                    model="text-embedding-3-small",
                    input=text,
                )
                return response.data[0].embedding
            except Exception:
                pass

        # Fallback: use a simple hash-based embedding (for development)
        return self._simple_embedding(text)

    def _simple_embedding(self, text: str, dim: int = 384) -> List[float]:
        """Generate a simple deterministic embedding for development."""
        import hashlib

        # Create a hash of the text
        hash_obj = hashlib.sha256(text.encode())
        hash_bytes = hash_obj.digest()

        # Convert to float array
        embedding = []
        for i in range(0, min(len(hash_bytes), dim * 4), 4):
            val = int.from_bytes(hash_bytes[i:i+4], 'big')
            # Normalize to [-1, 1]
            normalized = (val / 2**32) * 2 - 1
            embedding.append(normalized)

        # Pad or truncate
        if len(embedding) < dim:
            embedding.extend([0.0] * (dim - len(embedding)))
        else:
            embedding = embedding[:dim]

        # Normalize to unit vector
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = [x / norm for x in embedding]

        return embedding

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        a_np = np.array(a)
        b_np = np.array(b)

        dot = np.dot(a_np, b_np)
        norm_a = np.linalg.norm(a_np)
        norm_b = np.linalg.norm(b_np)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return float(dot / (norm_a * norm_b))

    async def get_memory_stats(self, user: User) -> Dict[str, Any]:
        """Get memory statistics for user."""
        # Total memories
        total_result = await self.db.execute(
            select(func.count(Memory.id)).where(
                Memory.user_id == user.id,
                Memory.is_active == True,
            )
        )
        total = total_result.scalar() or 0

        # By type
        type_result = await self.db.execute(
            select(Memory.memory_type, func.count(Memory.id))
            .where(Memory.user_id == user.id, Memory.is_active == True)
            .group_by(Memory.memory_type)
        )
        by_type = {row[0]: row[1] for row in type_result.all()}

        # Recent activity
        recent_result = await self.db.execute(
            select(func.count(Memory.id)).where(
                Memory.user_id == user.id,
                Memory.is_active == True,
                Memory.created_at >= datetime.now(timezone.utc) - __import__("datetime").timedelta(days=7),
            )
        )
        recent = recent_result.scalar() or 0

        return {
            "total_memories": total,
            "by_type": by_type,
            "recent_week": recent,
        }

