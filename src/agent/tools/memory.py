"""
Memory tools for agent knowledge management.

These tools allow the agent to:
- Write knowledge to persistent memory (markdown files)
- Read specific memory files
- Search through memories (hybrid: keyword + semantic)
- List available memory files

Memory is the agent's long-term knowledge store. The agent writes
its own memories - there's no special API, just markdown files.
"""

import logging
from typing import Optional

from src.agent.memory import MemoryManager
from src.agent.tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class WriteMemoryTool(BaseTool):
    """
    Write knowledge to persistent memory.

    The agent uses this to save important information for future
    reference. Memory is stored as markdown files in memory/*.md
    """

    name = "write_memory"
    description = (
        "Save important information to persistent memory for future reference. "
        "Use this to remember market insights, trade outcomes, strategy learnings, "
        "and anything else worth preserving. Content should be in markdown format."
    )
    category = "memory"

    def __init__(self, memory_manager: MemoryManager):
        super().__init__()
        self.memory = memory_manager

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": (
                        "File to write (e.g., 'markets.md', 'trades.md', 'strategies.md'). "
                        "Use descriptive names. Will be created in memory/ folder."
                    )
                },
                "content": {
                    "type": "string",
                    "description": "Markdown content to write. Will overwrite existing content."
                }
            },
            "required": ["filename", "content"]
        }

    async def execute(self, filename: str, content: str) -> ToolResult:
        try:
            await self.memory.write_memory(filename, content)
            return ToolResult(
                success=True,
                data=f"Memory saved to {filename}"
            )
        except Exception as e:
            logger.error(f"Failed to write memory: {e}")
            return ToolResult(success=False, error=str(e))


class AppendMemoryTool(BaseTool):
    """
    Append to an existing memory file.

    Use this to add new information without overwriting existing content.
    """

    name = "append_memory"
    description = (
        "Append new information to an existing memory file. "
        "Use this to add entries to a log-style memory (like trades.md) "
        "without losing previous content."
    )
    category = "memory"

    def __init__(self, memory_manager: MemoryManager):
        super().__init__()
        self.memory = memory_manager

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "File to append to (e.g., 'trades.md')"
                },
                "content": {
                    "type": "string",
                    "description": "Markdown content to append"
                }
            },
            "required": ["filename", "content"]
        }

    async def execute(self, filename: str, content: str) -> ToolResult:
        try:
            await self.memory.append_memory(filename, content)
            return ToolResult(
                success=True,
                data=f"Content appended to {filename}"
            )
        except Exception as e:
            logger.error(f"Failed to append memory: {e}")
            return ToolResult(success=False, error=str(e))


class ReadMemoryTool(BaseTool):
    """
    Read a specific memory file.

    Use this when you know exactly which file contains the information
    you need.
    """

    name = "read_memory"
    description = (
        "Read the contents of a specific memory file. "
        "Use this when you know which file contains the information you need."
    )
    category = "memory"

    def __init__(self, memory_manager: MemoryManager):
        super().__init__()
        self.memory = memory_manager

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "File to read (e.g., 'markets.md')"
                }
            },
            "required": ["filename"]
        }

    async def execute(self, filename: str) -> ToolResult:
        try:
            content = await self.memory.read_memory(filename)
            if not content:
                return ToolResult(
                    success=True,
                    data=f"Memory file '{filename}' is empty or doesn't exist"
                )
            return ToolResult(success=True, data=content)
        except Exception as e:
            logger.error(f"Failed to read memory: {e}")
            return ToolResult(success=False, error=str(e))


class SearchMemoryTool(BaseTool):
    """
    Search through memories using hybrid search.

    Combines keyword matching (FTS5) with semantic similarity (embeddings)
    for best recall. Use this when you're not sure which file contains
    the information you need.
    """

    name = "search_memory"
    description = (
        "Search through all memories using keyword and semantic matching. "
        "Use this to find relevant information when you don't know which "
        "file contains it. Returns the most relevant excerpts."
    )
    category = "memory"

    def __init__(self, memory_manager: MemoryManager):
        super().__init__()
        self.memory = memory_manager

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query - can be keywords or a natural language question"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 5
                }
            },
            "required": ["query"]
        }

    async def execute(self, query: str, limit: int = 5) -> ToolResult:
        try:
            results = await self.memory.search(query, k=limit)

            if not results:
                return ToolResult(
                    success=True,
                    data="No matching memories found"
                )

            # Format results
            formatted = []
            for r in results:
                formatted.append(f"## From {r['file']}\n{r['content'][:500]}...")

            return ToolResult(
                success=True,
                data="\n\n---\n\n".join(formatted)
            )
        except Exception as e:
            logger.error(f"Failed to search memory: {e}")
            return ToolResult(success=False, error=str(e))


class ListMemoryTool(BaseTool):
    """
    List all available memory files.

    Use this to see what memories exist before reading or searching.
    """

    name = "list_memories"
    description = (
        "List all available memory files. "
        "Use this to see what knowledge has been stored."
    )
    category = "memory"

    def __init__(self, memory_manager: MemoryManager):
        super().__init__()
        self.memory = memory_manager

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
        }

    async def execute(self) -> ToolResult:
        try:
            files = self.memory.list_memory_files()
            if not files:
                return ToolResult(
                    success=True,
                    data="No memory files exist yet"
                )

            return ToolResult(
                success=True,
                data=f"Memory files:\n- " + "\n- ".join(files)
            )
        except Exception as e:
            logger.error(f"Failed to list memories: {e}")
            return ToolResult(success=False, error=str(e))


def create_memory_tools(memory_manager: MemoryManager) -> list[BaseTool]:
    """Create all memory tools with the given memory manager."""
    return [
        WriteMemoryTool(memory_manager),
        AppendMemoryTool(memory_manager),
        ReadMemoryTool(memory_manager),
        SearchMemoryTool(memory_manager),
        ListMemoryTool(memory_manager),
    ]
