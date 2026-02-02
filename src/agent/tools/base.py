"""
Base Tool class and registry for agent tools.

Tools are the agent's interface to the outside world:
- Memory (read/write/search knowledge)
- Trading (get markets, place orders, check positions)
- Research (news, web search, market analysis)

Each tool has:
- name: Unique identifier
- description: What the tool does (shown to LLM)
- schema: JSON schema for parameters (OpenAI function format)
- execute(): Async function that performs the action
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Type

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """Result from a tool execution."""

    success: bool
    data: Any = None
    error: Optional[str] = None

    def __str__(self) -> str:
        if self.success:
            return str(self.data) if self.data is not None else "Success"
        return f"Error: {self.error}"


class BaseTool(ABC):
    """
    Base class for all agent tools.

    Tools provide the agent with capabilities to interact with
    the world - reading data, executing actions, etc.
    """

    name: str = "base_tool"
    description: str = "Base tool - override this"
    category: str = "general"

    def __init__(self, **kwargs):
        """Initialize tool with optional dependencies."""
        self._kwargs = kwargs

    @property
    @abstractmethod
    def parameters(self) -> dict:
        """
        JSON Schema for tool parameters.

        Returns a dict in JSON Schema format describing the parameters.
        """
        pass

    @property
    def schema(self) -> dict:
        """
        Get the full tool schema in OpenAI function format.

        This is what gets sent to the LLM.
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            }
        }

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool with given parameters.

        Args:
            **kwargs: Parameters matching the schema

        Returns:
            ToolResult with success status and data/error
        """
        pass

    async def __call__(self, **kwargs) -> ToolResult:
        """Allow calling tool directly."""
        return await self.execute(**kwargs)


class ToolRegistry:
    """
    Registry for managing available tools.

    Tools are registered by name and can be retrieved individually
    or as a complete list for the LLM.
    """

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}
        self._categories: dict[str, list[str]] = {}

    def register(self, tool: BaseTool):
        """Register a tool instance."""
        self._tools[tool.name] = tool

        # Track by category
        if tool.category not in self._categories:
            self._categories[tool.category] = []
        if tool.name not in self._categories[tool.category]:
            self._categories[tool.category].append(tool.name)

        logger.debug(f"Registered tool: {tool.name} ({tool.category})")

    def register_class(self, tool_class: Type[BaseTool], **kwargs):
        """Register a tool class (instantiates it)."""
        tool = tool_class(**kwargs)
        self.register(tool)

    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_all(self) -> list[BaseTool]:
        """Get all registered tools."""
        return list(self._tools.values())

    def get_by_category(self, category: str) -> list[BaseTool]:
        """Get all tools in a category."""
        names = self._categories.get(category, [])
        return [self._tools[n] for n in names if n in self._tools]

    def get_schemas(self, names: Optional[list[str]] = None) -> list[dict]:
        """
        Get tool schemas for the LLM.

        Args:
            names: Optional list of tool names to include.
                   If None, returns all tools.
        """
        if names is None:
            return [t.schema for t in self._tools.values()]

        schemas = []
        for name in names:
            if name in self._tools:
                schemas.append(self._tools[name].schema)
        return schemas

    def list_names(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

    def list_categories(self) -> list[str]:
        """List all tool categories."""
        return list(self._categories.keys())

    async def execute(self, name: str, **kwargs) -> ToolResult:
        """
        Execute a tool by name.

        Args:
            name: Tool name
            **kwargs: Tool parameters

        Returns:
            ToolResult
        """
        tool = self.get(name)
        if not tool:
            return ToolResult(
                success=False,
                error=f"Unknown tool: {name}"
            )

        try:
            return await tool.execute(**kwargs)
        except Exception as e:
            logger.error(f"Tool {name} execution failed: {e}")
            return ToolResult(
                success=False,
                error=str(e)
            )


# Global registry instance
tool_registry = ToolRegistry()


def register_tool(tool_class: Type[BaseTool]):
    """Decorator to register a tool class."""
    def wrapper(**kwargs):
        tool_registry.register_class(tool_class, **kwargs)
        return tool_class
    return wrapper
