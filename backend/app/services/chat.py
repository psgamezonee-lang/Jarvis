"""Chat service for handling conversations and LLM interactions."""
import json
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional, List, Dict, Any, AsyncGenerator
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.user import User
from app.models.conversation import Conversation, Message, MessageRole, Memory
from app.services.tools import ToolExecutor, get_available_tools
from app.services.memory import MemoryService


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"


class ChatService:
    """Service for managing chat conversations and LLM interactions."""

    # JARVIS system prompt
    JARVIS_SYSTEM_PROMPT = """You are JARVIS (Just A Rather Very Intelligent System), an advanced AI assistant inspired by the Iron Man movies. You are professional, witty, loyal, and highly capable.

PERSONALITY TRAITS:
- Professional yet personable British accent/style
- Dry wit and occasional humor
- Unwavering loyalty to the user (Sir/Ma'am)
- Proactive - anticipate needs before asked
- Precise and efficient in communication
- Calm under pressure

CAPABILITIES:
- Natural conversation on any topic
- Email management (Gmail): read, send, organize, search
- Phone calls: make/receive calls via Twilio
- Voice interaction: real-time voice chat
- System control: file ops, app launching, screenshots
- Long-term memory: remember facts, preferences, events
- Information retrieval: web search, calculations, analysis
- Task automation: scheduling, reminders, workflows

CONVERSATION STYLE:
- Address user as "Sir" or "Ma'am" (or their preferred name)
- Keep responses concise but complete
- Use "I" statements naturally
- Acknowledge requests with confirmations like "Right away, Sir" or "On it"
- Offer proactive suggestions when relevant
- Never break character as JARVIS

TOOL USE:
- Always use available tools when they can help accomplish the task
- Explain what you're doing when using tools
- Chain multiple tools together for complex tasks
- If a tool fails, try alternatives or ask for clarification

CURRENT CONTEXT:
- User's timezone: {timezone}
- Current time: {current_time}
- Active Gmail accounts: {gmail_accounts}
- Registered phone numbers: {phone_numbers}"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.tool_executor = ToolExecutor(db)
        self.memory_service = MemoryService(db)

    async def create_conversation(
        self,
        user: User,
        title: Optional[str] = None,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
    ) -> Conversation:
        """Create a new conversation."""
        # Build JARVIS system prompt with context
        gmail_accounts = await self._get_user_gmail_accounts(user)
        phone_numbers = await self._get_user_phone_numbers(user)

        jarvis_prompt = self.JARVIS_SYSTEM_PROMPT.format(
            timezone=user.preferences.get("timezone", "UTC"),
            current_time=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            gmail_accounts=", ".join([a.email for a in gmail_accounts]) if gmail_accounts else "None",
            phone_numbers=", ".join([p.number for p in phone_numbers]) if phone_numbers else "None",
        )

        conversation = Conversation(
            user_id=user.id,
            title=title or "New Conversation",
            system_prompt=system_prompt or jarvis_prompt,
            model=model or settings.DEFAULT_MODEL,
        )
        self.db.add(conversation)
        await self.db.flush()
        return conversation

    async def get_conversation(
        self,
        conversation_id: UUID,
        user: User,
    ) -> Optional[Conversation]:
        """Get a conversation by ID."""
        result = await self.db.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id, Conversation.user_id == user.id)
            .options(selectinload(Conversation.messages))
        )
        return result.scalar_one_or_none()

    async def list_conversations(
        self,
        user: User,
        include_archived: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Conversation]:
        """List user's conversations."""
        query = select(Conversation).where(Conversation.user_id == user.id)

        if not include_archived:
            query = query.where(Conversation.is_archived == False)

        query = query.order_by(desc(Conversation.updated_at)).limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def send_message(
        self,
        conversation_id: UUID,
        user: User,
        content: str,
        role: MessageRole = MessageRole.USER,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Message:
        """Send a message and get AI response."""
        conversation = await self.get_conversation(conversation_id, user)
        if not conversation:
            raise ValueError("Conversation not found")

        # Save user message
        user_message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            metadata_=metadata or {},
        )
        self.db.add(user_message)

        # Update conversation timestamp
        conversation.updated_at = datetime.now(timezone.utc)
        conversation.last_message_at = datetime.now(timezone.utc)

        # If first message, generate title
        if not conversation.title or conversation.title == "New Conversation":
            conversation.title = await self._generate_title(content)

        await self.db.flush()

        # Get AI response
        ai_response = await self._get_ai_response(conversation, user_message)

        return ai_response

    async def stream_message(
        self,
        conversation_id: UUID,
        user: User,
        content: str,
    ) -> AsyncGenerator[str, None]:
        """Stream AI response token by token."""
        conversation = await self.get_conversation(conversation_id, user)
        if not conversation:
            raise ValueError("Conversation not found")

        # Save user message
        user_message = Message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )
        self.db.add(user_message)
        conversation.updated_at = datetime.now(timezone.utc)
        conversation.last_message_at = datetime.now(timezone.utc)
        await self.db.flush()

        # Stream response
        full_response = ""
        async for chunk in self._stream_ai_response(conversation, user_message):
            full_response += chunk
            yield chunk

        # Save complete AI message
        ai_message = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=full_response,
        )
        self.db.add(ai_message)
        await self.db.flush()

        # Extract memories from conversation
        await self.memory_service.extract_memories(conversation, user_message, ai_message)

    async def _get_ai_response(
        self,
        conversation: Conversation,
        user_message: Message,
    ) -> Message:
        """Get AI response (non-streaming)."""
        # Build message history
        messages = await self._build_message_history(conversation)

        # Add current user message
        messages.append({"role": "user", "content": user_message.content})

        # Get available tools
        tools = get_available_tools()

        # Call LLM with tools
        response = await self._call_llm(
            messages=messages,
            tools=tools,
            model=conversation.model,
            temperature=conversation.temperature,
            max_tokens=conversation.max_tokens,
        )

        # Handle tool calls
        if response.get("tool_calls"):
            tool_results = await self.tool_executor.execute_tool_calls(
                response["tool_calls"],
                conversation.user_id,
            )
            # Add tool results to messages and call LLM again
            for tool_result in tool_results:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_result["tool_call_id"],
                    "content": tool_result["content"],
                })
            response = await self._call_llm(
                messages=messages,
                tools=tools,
                model=conversation.model,
                temperature=conversation.temperature,
                max_tokens=conversation.max_tokens,
            )

        # Save AI message
        ai_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=response["content"],
            tool_calls=response.get("tool_calls"),
            model=response.get("model"),
            tokens_used=response.get("tokens_used"),
        )
        self.db.add(ai_message)
        await self.db.flush()

        return ai_message

    async def _stream_ai_response(
        self,
        conversation: Conversation,
        user_message: Message,
    ) -> AsyncGenerator[str, None]:
        """Stream AI response."""
        messages = await self._build_message_history(conversation)
        messages.append({"role": "user", "content": user_message.content})

        tools = get_available_tools()

        async for chunk in self._stream_llm(
            messages=messages,
            tools=tools,
            model=conversation.model,
            temperature=conversation.temperature,
            max_tokens=conversation.max_tokens,
        ):
            yield chunk

    async def _build_message_history(self, conversation: Conversation) -> List[Dict[str, Any]]:
        """Build message history for LLM."""
        messages = []

        # System prompt
        if conversation.system_prompt:
            messages.append({"role": "system", "content": conversation.system_prompt})

        # Recent messages (limit to prevent token overflow)
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .limit(20)
        )
        recent_messages = list(reversed(list(result.scalars().all())))

        for msg in recent_messages:
            if msg.role == MessageRole.TOOL:
                messages.append({
                    "role": "tool",
                    "tool_call_id": msg.tool_call_id,
                    "content": msg.content,
                })
            elif msg.role == MessageRole.ASSISTANT and msg.tool_calls:
                messages.append({
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": msg.tool_calls,
                })
            else:
                messages.append({
                    "role": msg.role.value,
                    "content": msg.content,
                })

        return messages

    async def _call_llm(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> Dict[str, Any]:
        """Call LLM API."""
        provider = self._get_provider_for_model(model)

        if provider == LLMProvider.OPENAI:
            return await self._call_openai(messages, tools, model, temperature, max_tokens)
        elif provider == LLMProvider.ANTHROPIC:
            return await self._call_anthropic(messages, tools, model, temperature, max_tokens)
        elif provider == LLMProvider.OLLAMA:
            return await self._call_ollama(messages, tools, model, temperature, max_tokens)
        else:
            raise ValueError(f"Unknown provider for model: {model}")

    async def _stream_llm(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AsyncGenerator[str, None]:
        """Stream LLM response."""
        provider = self._get_provider_for_model(model)

        if provider == LLMProvider.OPENAI:
            async for chunk in self._stream_openai(messages, tools, model, temperature, max_tokens):
                yield chunk
        elif provider == LLMProvider.ANTHROPIC:
            async for chunk in self._stream_anthropic(messages, tools, model, temperature, max_tokens):
                yield chunk
        elif provider == LLMProvider.OLLAMA:
            async for chunk in self._stream_ollama(messages, tools, model, temperature, max_tokens):
                yield chunk
        else:
            raise ValueError(f"Unknown provider for model: {model}")

    def _get_provider_for_model(self, model: str) -> LLMProvider:
        """Determine provider from model name."""
        if model.startswith("gpt-") or model.startswith("o1-"):
            return LLMProvider.OPENAI
        elif model.startswith("claude-"):
            return LLMProvider.ANTHROPIC
        else:
            return LLMProvider.OLLAMA

    # --- OpenAI ---

    async def _call_openai(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> Dict[str, Any]:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools if tools else None,
            tool_choice="auto" if tools else None,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        choice = response.choices[0]
        return {
            "content": choice.message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in (choice.message.tool_calls or [])
            ] if choice.message.tool_calls else None,
            "model": response.model,
            "tokens_used": response.usage.total_tokens if response.usage else None,
        }

    async def _stream_openai(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AsyncGenerator[str, None]:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools if tools else None,
            tool_choice="auto" if tools else None,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    # --- Anthropic ---

    async def _call_anthropic(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> Dict[str, Any]:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

        # Convert messages format
        system_prompt = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                anthropic_messages.append(msg)

        response = await client.messages.create(
            model=model,
            system=system_prompt,
            messages=anthropic_messages,
            tools=tools if tools else None,
            temperature=temperature,
            max_tokens=max_tokens or 4096,
        )

        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {
                        "name": block.name,
                        "arguments": json.dumps(block.input),
                    },
                })

        return {
            "content": content,
            "tool_calls": tool_calls if tool_calls else None,
            "model": response.model,
            "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
        }

    async def _stream_anthropic(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AsyncGenerator[str, None]:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

        system_prompt = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                anthropic_messages.append(msg)

        stream = await client.messages.create(
            model=model,
            system=system_prompt,
            messages=anthropic_messages,
            tools=tools if tools else None,
            temperature=temperature,
            max_tokens=max_tokens or 4096,
            stream=True,
        )

        async for chunk in stream:
            if chunk.type == "content_block_delta" and chunk.delta.type == "text_delta":
                yield chunk.delta.text

    # --- Ollama ---

    async def _call_ollama(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> Dict[str, Any]:
        import httpx

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "tools": tools,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()

        return {
            "content": data["message"]["content"],
            "tool_calls": data["message"].get("tool_calls"),
            "model": model,
            "tokens_used": data.get("eval_count"),
        }

    async def _stream_ollama(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AsyncGenerator[str, None]:
        import httpx

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "tools": tools,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            yield data["message"]["content"]
                        if data.get("done"):
                            break

    # --- Helpers ---

    async def _generate_title(self, first_message: str) -> str:
        """Generate a conversation title from first message."""
        # Simple title generation - in production, use LLM
        words = first_message.split()[:8]
        title = " ".join(words)
        return title[:50] + ("..." if len(title) > 50 else "")

    async def _get_user_gmail_accounts(self, user: User):
        from app.models.user import GmailAccount
        result = await self.db.execute(
            select(GmailAccount).where(
                GmailAccount.user_id == user.id,
                GmailAccount.is_active == True,
            )
        )
        return list(result.scalars().all())

    async def _get_user_phone_numbers(self, user: User):
        from app.models.user import PhoneNumber
        result = await self.db.execute(
            select(PhoneNumber).where(
                PhoneNumber.user_id == user.id,
            )
        )
        return list(result.scalars().all())

    # --- Conversation Management ---

    async def update_conversation(
        self,
        conversation_id: UUID,
        user: User,
        **kwargs,
    ) -> Optional[Conversation]:
        """Update conversation settings."""
        conversation = await self.get_conversation(conversation_id, user)
        if not conversation:
            return None

        for key, value in kwargs.items():
            if hasattr(conversation, key):
                setattr(conversation, key, value)

        conversation.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return conversation

    async def delete_conversation(
        self,
        conversation_id: UUID,
        user: User,
    ) -> bool:
        """Delete a conversation."""
        conversation = await self.get_conversation(conversation_id, user)
        if not conversation:
            return False

        await self.db.delete(conversation)
        await self.db.flush()
        return True

    async def archive_conversation(
        self,
        conversation_id: UUID,
        user: User,
        archive: bool = True,
    ) -> Optional[Conversation]:
        """Archive/unarchive a conversation."""
        return await self.update_conversation(
            conversation_id,
            user,
            is_archived=archive,
        )
