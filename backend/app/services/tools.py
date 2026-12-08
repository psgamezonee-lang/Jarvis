"""Tools service for function calling capabilities."""
import json
import asyncio
import os
import subprocess
import platform
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Callable
from uuid import UUID
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.gmail import GmailService
from app.services.phone import PhoneService
from app.services.system import SystemService
from app.services.memory import MemoryService


@dataclass
class Tool:
    """Tool definition for function calling."""
    name: str
    description: str
    parameters: Dict[str, Any]
    function: Callable


class ToolExecutor:
    """Executes tool calls from LLM."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.gmail_service = GmailService(db)
        self.phone_service = PhoneService(db)
        self.system_service = SystemService(db)
        self.memory_service = MemoryService(db)
        self._tools = self._register_tools()

    def _register_tools(self) -> Dict[str, Tool]:
        """Register all available tools."""
        tools = {}

        # Gmail tools
        tools["gmail_list_emails"] = Tool(
            name="gmail_list_emails",
            description="List emails from Gmail with optional filters",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Gmail search query (e.g., 'is:unread', 'from:john@example.com', 'subject:meeting')"},
                    "max_results": {"type": "integer", "description": "Maximum number of emails to return", "default": 20},
                    "label_ids": {"type": "array", "items": {"type": "string"}, "description": "Filter by label IDs"},
                },
                "required": [],
            },
            function=self.gmail_service.list_emails,
        )

        tools["gmail_get_email"] = Tool(
            name="gmail_get_email",
            description="Get full content of a specific email",
            parameters={
                "type": "object",
                "properties": {
                    "email_id": {"type": "string", "description": "Gmail message ID"},
                    "format": {"type": "string", "enum": ["full", "metadata", "minimal"], "default": "full"},
                },
                "required": ["email_id"],
            },
            function=self.gmail_service.get_email,
        )

        tools["gmail_send_email"] = Tool(
            name="gmail_send_email",
            description="Send an email via Gmail",
            parameters={
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email address"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body (HTML supported)"},
                    "cc": {"type": "string", "description": "CC recipient"},
                    "bcc": {"type": "string", "description": "BCC recipient"},
                    "reply_to_id": {"type": "string", "description": "Message ID to reply to"},
                    "attachments": {"type": "array", "items": {"type": "string"}, "description": "File paths to attach"},
                },
                "required": ["to", "subject", "body"],
            },
            function=self.gmail_service.send_email,
        )

        tools["gmail_reply_email"] = Tool(
            name="gmail_reply_email",
            description="Reply to an existing email",
            parameters={
                "type": "object",
                "properties": {
                    "email_id": {"type": "string", "description": "Gmail message ID to reply to"},
                    "body": {"type": "string", "description": "Reply body (HTML supported)"},
                    "reply_all": {"type": "boolean", "default": False},
                },
                "required": ["email_id", "body"],
            },
            function=self.gmail_service.reply_email,
        )

        tools["gmail_modify_email"] = Tool(
            name="gmail_modify_email",
            description="Modify email labels (archive, trash, star, etc.)",
            parameters={
                "type": "object",
                "properties": {
                    "email_id": {"type": "string", "description": "Gmail message ID"},
                    "add_labels": {"type": "array", "items": {"type": "string"}, "description": "Labels to add"},
                    "remove_labels": {"type": "array", "items": {"type": "string"}, "description": "Labels to remove"},
                },
                "required": ["email_id"],
            },
            function=self.gmail_service.modify_email,
        )

        tools["gmail_list_labels"] = Tool(
            name="gmail_list_labels",
            description="List all Gmail labels",
            parameters={"type": "object", "properties": {}},
            function=self.gmail_service.list_labels,
        )

        tools["gmail_create_label"] = Tool(
            name="gmail_create_label",
            description="Create a new Gmail label",
            parameters={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Label name"},
                    "label_list_visibility": {"type": "string", "enum": ["labelShow", "labelHide"], "default": "labelShow"},
                    "message_list_visibility": {"type": "string", "enum": ["show", "hide"], "default": "show"},
                },
                "required": ["name"],
            },
            function=self.gmail_service.create_label,
        )

        tools["gmail_search_emails"] = Tool(
            name="gmail_search_emails",
            description="Search emails with advanced query",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Advanced Gmail search query"},
                    "max_results": {"type": "integer", "default": 50},
                },
                "required": ["query"],
            },
            function=self.gmail_service.search_emails,
        )

        # Phone tools
        tools["phone_make_call"] = Tool(
            name="phone_make_call",
            description="Make a phone call via Twilio",
            parameters={
                "type": "object",
                "properties": {
                    "to_number": {"type": "string", "description": "Destination phone number in E.164 format (+15551234567)"},
                    "from_number": {"type": "string", "description": "Caller ID (must be verified Twilio number)"},
                    "message": {"type": "string", "description": "Text message to speak (TTS) - for automated calls"},
                    "record": {"type": "boolean", "default": True},
                    "timeout": {"type": "integer", "default": 30},
                },
                "required": ["to_number"],
            },
            function=self.phone_service.make_call,
        )

        tools["phone_send_sms"] = Tool(
            name="phone_send_sms",
            description="Send an SMS message via Twilio",
            parameters={
                "type": "object",
                "properties": {
                    "to_number": {"type": "string", "description": "Destination phone number in E.164 format"},
                    "from_number": {"type": "string", "description": "Sender phone number (verified Twilio number)"},
                    "body": {"type": "string", "description": "Message body"},
                },
                "required": ["to_number", "body"],
            },
            function=self.phone_service.send_sms,
        )

        tools["phone_get_call_history"] = Tool(
            name="phone_get_call_history",
            description="Get call history",
            parameters={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 20},
                    "status": {"type": "string", "description": "Filter by status"},
                },
                "required": [],
            },
            function=self.phone_service.get_call_history,
        )

        tools["phone_get_recording"] = Tool(
            name="phone_get_recording",
            description="Get call recording and transcription",
            parameters={
                "type": "object",
                "properties": {
                    "call_sid": {"type": "string", "description": "Twilio Call SID"},
                },
                "required": ["call_sid"],
            },
            function=self.phone_service.get_recording,
        )

        # System tools
        tools["system_get_info"] = Tool(
            name="system_get_info",
            description="Get system information (CPU, memory, disk, OS)",
            parameters={"type": "object", "properties": {}},
            function=self.system_service.get_system_info,
        )

        tools["system_run_command"] = Tool(
            name="system_run_command",
            description="Run a shell command",
            parameters={
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Command to execute"},
                    "cwd": {"type": "string", "description": "Working directory"},
                    "timeout": {"type": "integer", "default": 30},
                },
                "required": ["command"],
            },
            function=self.system_service.run_command,
        )

        tools["system_open_app"] = Tool(
            name="system_open_app",
            description="Open an application",
            parameters={
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "Application name or path"},
                    "args": {"type": "array", "items": {"type": "string"}, "description": "Command line arguments"},
                },
                "required": ["app_name"],
            },
            function=self.system_service.open_app,
        )

        tools["system_take_screenshot"] = Tool(
            name="system_take_screenshot",
            description="Take a screenshot",
            parameters={
                "type": "object",
                "properties": {
                    "monitor": {"type": "integer", "description": "Monitor number (0 for all)", "default": 0},
                    "save_path": {"type": "string", "description": "Path to save screenshot"},
                },
                "required": [],
            },
            function=self.system_service.take_screenshot,
        )

        tools["system_get_running_processes"] = Tool(
            name="system_get_running_processes",
            description="Get list of running processes",
            parameters={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 20},
                },
                "required": [],
            },
            function=self.system_service.get_running_processes,
        )

        tools["system_file_operation"] = Tool(
            name="system_file_operation",
            description="Perform file operations (read, write, list, delete, copy, move)",
            parameters={
                "type": "object",
                "properties": {
                    "operation": {"type": "string", "enum": ["read", "write", "list", "delete", "copy", "move", "mkdir"], "description": "Operation to perform"},
                    "path": {"type": "string", "description": "File/directory path"},
                    "content": {"type": "string", "description": "Content for write operation"},
                    "destination": {"type": "string", "description": "Destination for copy/move"},
                },
                "required": ["operation", "path"],
            },
            function=self.system_service.file_operation,
        )

        # Memory tools
        tools["memory_store"] = Tool(
            name="memory_store",
            description="Store a memory for long-term recall",
            parameters={
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "Memory content"},
                    "memory_type": {"type": "string", "enum": ["fact", "preference", "event", "skill", "contact", "other"], "default": "fact"},
                    "importance": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.5},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["content"],
            },
            function=self.memory_service.store_memory,
        )

        tools["memory_recall"] = Tool(
            name="memory_recall",
            description="Recall memories by query",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "memory_type": {"type": "string", "description": "Filter by memory type"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
            function=self.memory_service.recall_memories,
        )

        tools["memory_get_recent"] = Tool(
            name="memory_get_recent",
            description="Get recent memories",
            parameters={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 10},
                },
                "required": [],
            },
            function=self.memory_service.get_recent_memories,
        )

        # Utility tools
        tools["get_current_time"] = Tool(
            name="get_current_time",
            description="Get current date and time",
            parameters={
                "type": "object",
                "properties": {
                    "timezone": {"type": "string", "description": "Timezone (e.g., 'America/New_York', 'UTC')"},
                },
                "required": [],
            },
            function=self._get_current_time,
        )

        tools["calculate"] = Tool(
            name="calculate",
            description="Perform mathematical calculations",
            parameters={
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "Mathematical expression to evaluate"},
                },
                "required": ["expression"],
            },
            function=self._calculate,
        )

        tools["web_search"] = Tool(
            name="web_search",
            description="Search the web for information",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "num_results": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
            function=self._web_search,
        )

        return tools

    def get_tools(self) -> List[Dict[str, Any]]:
        """Get tools in OpenAI function calling format."""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]

    async def execute_tool_calls(
        self,
        tool_calls: List[Dict[str, Any]],
        user_id: UUID,
    ) -> List[Dict[str, Any]]:
        """Execute multiple tool calls and return results."""
        results = []

        for tool_call in tool_calls:
            try:
                function_name = tool_call["function"]["name"]
                arguments = json.loads(tool_call["function"]["arguments"])

                if function_name not in self._tools:
                    result = {
                        "tool_call_id": tool_call["id"],
                        "content": f"Error: Unknown tool '{function_name}'",
                        "error": True,
                    }
                else:
                    tool = self._tools[function_name]
                    # Add user_id to arguments if the function expects it
                    if "user_id" in tool.function.__code__.co_varnames:
                        arguments["user_id"] = user_id

                    result_content = await tool.function(**arguments)
                    result = {
                        "tool_call_id": tool_call["id"],
                        "content": json.dumps(result_content) if not isinstance(result_content, str) else result_content,
                        "error": False,
                    }
            except Exception as e:
                result = {
                    "tool_call_id": tool_call.get("id", "unknown"),
                    "content": f"Error executing tool: {str(e)}",
                    "error": True,
                }

            results.append(result)

        return results

    # --- Utility Functions ---

    async def _get_current_time(self, timezone: str = "UTC") -> Dict[str, Any]:
        """Get current time in specified timezone."""
        import pytz
        from datetime import datetime

        try:
            tz = pytz.timezone(timezone)
        except pytz.UnknownTimeZoneError:
            tz = pytz.UTC

        now = datetime.now(tz)
        return {
            "timezone": str(tz),
            "datetime": now.isoformat(),
            "date": now.date().isoformat(),
            "time": now.time().isoformat(),
            "timestamp": now.timestamp(),
            "day_of_week": now.strftime("%A"),
        }

    async def _calculate(self, expression: str) -> Dict[str, Any]:
        """Safely evaluate a mathematical expression."""
        # Safe evaluation - only allow math operations
        allowed_names = {
            k: v for k, v in __import__("math").__dict__.items() if not k.startswith("_")
        }
        allowed_names.update({"abs": abs, "round": round, "min": min, "max": max, "sum": sum})

        try:
            # Basic safety: only allow numbers, operators, parentheses, and math functions
            import re
            if not re.match(r'^[\d\s\+\-\*\/\(\)\.\,\w]+$', expression):
                return {"error": "Invalid characters in expression"}

            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return {"expression": expression, "result": result}
        except Exception as e:
            return {"expression": expression, "error": str(e)}

    async def _web_search(self, query: str, num_results: int = 5) -> Dict[str, Any]:
        """Search the web (placeholder - would integrate with search API)."""
        # This would integrate with a search API like SerpAPI, Bing, or Google Custom Search
        # For now, return a placeholder
        return {
            "query": query,
            "results": [
                {
                    "title": f"Search result for '{query}'",
                    "snippet": "This is a placeholder. Integrate with a real search API.",
                    "url": "https://example.com",
                }
                for _ in range(num_results)
            ],
            "note": "Web search not fully implemented - add SerpAPI or similar",
        }


def get_available_tools() -> List[Dict[str, Any]]:
    """Get available tools in OpenAI format (for use without DB session)."""
    # Return static tool definitions for LLM
    return [
        # Gmail
        {
            "type": "function",
            "function": {
                "name": "gmail_list_emails",
                "description": "List emails from Gmail with optional filters",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Gmail search query"},
                        "max_results": {"type": "integer", "default": 20},
                        "label_ids": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "gmail_get_email",
                "description": "Get full content of a specific email",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "email_id": {"type": "string"},
                        "format": {"type": "string", "enum": ["full", "metadata", "minimal"], "default": "full"},
                    },
                    "required": ["email_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "gmail_send_email",
                "description": "Send an email via Gmail",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "to": {"type": "string"},
                        "subject": {"type": "string"},
                        "body": {"type": "string"},
                        "cc": {"type": "string"},
                        "bcc": {"type": "string"},
                        "reply_to_id": {"type": "string"},
                    },
                    "required": ["to", "subject", "body"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "gmail_reply_email",
                "description": "Reply to an existing email",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "email_id": {"type": "string"},
                        "body": {"type": "string"},
                        "reply_all": {"type": "boolean", "default": False},
                    },
                    "required": ["email_id", "body"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "gmail_modify_email",
                "description": "Modify email labels",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "email_id": {"type": "string"},
                        "add_labels": {"type": "array", "items": {"type": "string"}},
                        "remove_labels": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["email_id"],
                },
            },
        },
        # Phone
        {
            "type": "function",
            "function": {
                "name": "phone_make_call",
                "description": "Make a phone call via Twilio",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "to_number": {"type": "string"},
                        "from_number": {"type": "string"},
                        "message": {"type": "string"},
                        "record": {"type": "boolean", "default": True},
                    },
                    "required": ["to_number"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "phone_send_sms",
                "description": "Send an SMS message",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "to_number": {"type": "string"},
                        "from_number": {"type": "string"},
                        "body": {"type": "string"},
                    },
                    "required": ["to_number", "body"],
                },
            },
        },
        # System
        {
            "type": "function",
            "function": {
                "name": "system_get_info",
                "description": "Get system information",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "system_run_command",
                "description": "Run a shell command",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                        "timeout": {"type": "integer", "default": 30},
                    },
                    "required": ["command"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "system_take_screenshot",
                "description": "Take a screenshot",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "monitor": {"type": "integer", "default": 0},
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "system_file_operation",
                "description": "Perform file operations",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "operation": {"type": "string", "enum": ["read", "write", "list", "delete", "copy", "move", "mkdir"]},
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                        "destination": {"type": "string"},
                    },
                    "required": ["operation", "path"],
                },
            },
        },
        # Memory
        {
            "type": "function",
            "function": {
                "name": "memory_store",
                "description": "Store a memory for long-term recall",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string"},
                        "memory_type": {"type": "string", "enum": ["fact", "preference", "event", "skill", "contact", "other"]},
                        "importance": {"type": "number", "minimum": 0, "maximum": 1},
                        "tags": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["content"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "memory_recall",
                "description": "Recall memories by query",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "memory_type": {"type": "string"},
                        "limit": {"type": "integer", "default": 10},
                    },
                    "required": ["query"],
                },
            },
        },
        # Utility
        {
            "type": "function",
            "function": {
                "name": "get_current_time",
                "description": "Get current date and time",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "timezone": {"type": "string"},
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "calculate",
                "description": "Perform mathematical calculations",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string"},
                    },
                    "required": ["expression"],
                },
            },
        },
    ]