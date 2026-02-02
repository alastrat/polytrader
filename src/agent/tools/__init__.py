"""
Agent Tools Module.

Tools are the agent's interface to the outside world:
- Memory: Persistent knowledge storage and retrieval
- Trading: Market data and order execution
- Research: Web search, news, and calculations

Tools follow a consistent interface (BaseTool) and are
registered with a ToolRegistry for easy discovery.
"""

from src.agent.tools.base import (
    BaseTool,
    ToolResult,
    ToolRegistry,
    tool_registry,
    register_tool,
)
from src.agent.tools.memory import (
    WriteMemoryTool,
    AppendMemoryTool,
    ReadMemoryTool,
    SearchMemoryTool,
    ListMemoryTool,
    create_memory_tools,
)
from src.agent.tools.trading import (
    GetMarketsTool,
    GetMarketDetailTool,
    GetMarketPriceTool,
    GetPositionsTool,
    GetOrdersTool,
    PlaceOrderTool,
    CancelOrderTool,
    GetBalanceTool,
    create_trading_tools,
)
from src.agent.tools.research import (
    WebSearchTool,
    FetchWebPageTool,
    GetNewsTool,
    GetCurrentDateTimeTool,
    CalculateTool,
    create_research_tools,
)

__all__ = [
    # Base
    "BaseTool",
    "ToolResult",
    "ToolRegistry",
    "tool_registry",
    "register_tool",
    # Memory tools
    "WriteMemoryTool",
    "AppendMemoryTool",
    "ReadMemoryTool",
    "SearchMemoryTool",
    "ListMemoryTool",
    "create_memory_tools",
    # Trading tools
    "GetMarketsTool",
    "GetMarketDetailTool",
    "GetMarketPriceTool",
    "GetPositionsTool",
    "GetOrdersTool",
    "PlaceOrderTool",
    "CancelOrderTool",
    "GetBalanceTool",
    "create_trading_tools",
    # Research tools
    "WebSearchTool",
    "FetchWebPageTool",
    "GetNewsTool",
    "GetCurrentDateTimeTool",
    "CalculateTool",
    "create_research_tools",
]
