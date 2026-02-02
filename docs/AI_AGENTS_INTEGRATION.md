# AI Agents Integration Plan

## Overview

This document outlines the integration plan for incorporating the official [Polymarket/agents](https://github.com/Polymarket/agents) framework into our PolyTrader dashboard. The goal is to enable AI-powered autonomous trading agents that can compete with different strategies.

## Architectural Philosophy

Based on insights from [Cognition's "Don't Build Multi-Agents"](https://cognition.ai/blog/dont-build-multi-agents) and analysis of production agent systems, we adopt these core principles:

### 1. Single Agent, Not Multi-Agent

> "Share context, and share full agent traces, not just individual messages."

**Why**: Multi-agent systems fail because:
- Decision-making becomes too dispersed
- Context sharing between agents is insufficient
- Parallel agents make conflicting implicit decisions

**Our Approach**: Each trading bot has ONE agent with full context continuity. No orchestrator-worker patterns.

### 2. Serial by Default, Parallel Explicitly

> Mental model shifts from "what do I need to lock?" to "what's safe to parallelize?"

**Implementation**: Lane-based command queue where:
- Each agent session has its own dedicated lane (serial execution)
- Only explicitly safe operations (market data fetching, news retrieval) run in parallel lanes
- No async/await spaghetti - queue handles race conditions

### 3. Unlimited Memory via Compression

> "For long-duration tasks, introduce an LLM specifically designed to compress conversation history into essential details."

**Memory Architecture**:
- **Session Transcripts**: JSONL files with full conversation history
- **Memory Files**: Markdown files the agent writes itself (`memory/*.md`)
- **Context Compaction**: When context window fills, summarize older history
- **No Forgetting**: Memory persists forever with equal weight (no decay)

### 4. Hybrid Memory Search

Combine semantic understanding with exact matching:
- **Vector Search**: SQLite with embeddings for semantic similarity
- **Keyword Search**: FTS5 for exact phrase matching
- Search "authentication bug" finds both "auth issues" (semantic) AND exact matches

---

## Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              POLYTRADER AGENT                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    ┌──────────────────┐    ┌──────────────────────────┐  │
│  │   CHANNELS   │    │  GATEWAY SERVER  │    │      AGENT RUNNER        │  │
│  │              │    │                  │    │                          │  │
│  │  • API       │───▶│  • Session Mgmt  │───▶│  • Model Selection       │  │
│  │  • WebSocket │    │  • Lane Queue    │    │  • Prompt Assembly       │  │
│  │  • Cron      │    │  • Task Coord    │    │  • Memory Loading        │  │
│  │  • Dashboard │    │                  │    │  • Context Window Guard  │  │
│  └──────────────┘    └──────────────────┘    └───────────┬──────────────┘  │
│                                                          │                  │
│                                                          ▼                  │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                         AGENTIC LOOP                                  │  │
│  │                                                                       │  │
│  │   ┌─────────┐    ┌─────────────┐    ┌──────────┐    ┌─────────────┐  │  │
│  │   │   LLM   │───▶│ Tool Call?  │───▶│ Execute  │───▶│ Add Result  │  │  │
│  │   │   API   │    │             │    │  Tool    │    │ to Context  │  │  │
│  │   └─────────┘    └──────┬──────┘    └──────────┘    └──────┬──────┘  │  │
│  │        ▲                │ No                               │         │  │
│  │        │                ▼                                  │         │  │
│  │        │         ┌─────────────┐                           │         │  │
│  │        │         │   Final     │                           │         │  │
│  │        └─────────│  Response   │◀──────────────────────────┘         │  │
│  │                  └─────────────┘     (repeat until done or max turns) │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                         MEMORY SYSTEM                                 │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐   │  │
│  │  │ Session JSONL   │  │  Memory/*.md    │  │   Hybrid Search     │   │  │
│  │  │                 │  │                 │  │                     │   │  │
│  │  │ • Full history  │  │ • Agent writes  │  │ • Vector (SQLite)   │   │  │
│  │  │ • Tool calls    │  │ • Persists ever │  │ • Keyword (FTS5)    │   │  │
│  │  │ • Results       │  │ • Market memory │  │ • Smart sync        │   │  │
│  │  │ • Compaction    │  │ • Trade history │  │                     │   │  │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                           TOOLS                                       │  │
│  │                                                                       │  │
│  │  • Polymarket API (markets, orders, positions)                        │  │
│  │  • News/Research (NewsAPI, web search, RAG)                           │  │
│  │  • Memory (read/write markdown files)                                 │  │
│  │  • Analytics (performance, P&L calculations)                          │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Execution Flow

1. **Request arrives** via channel (API call, scheduled cron, dashboard action)
2. **Gateway Server** routes to correct session lane (serial queue per agent)
3. **Agent Runner**:
   - Selects model (with fallback chain)
   - Loads memory files + session history
   - Assembles dynamic system prompt with available tools
   - Checks context window - compacts if near limit
4. **Agentic Loop**:
   - LLM generates response (may include tool calls)
   - If tool call → execute → add result to context → loop
   - Repeat until final text or max turns (~20)
5. **Response Path**:
   - Result returned to channel
   - Session persisted to JSONL
   - Memory files updated if agent wrote to them

## Polymarket/agents Repository (Reference)

We'll adapt components from the official repo while following our single-agent architecture:

| Component | Their Approach | Our Adaptation |
|-----------|---------------|----------------|
| **Executor** | LangChain + OpenAI | Provider-agnostic with fallback chain |
| **RAG** | ChromaDB | SQLite + FTS5 (hybrid search) |
| **Memory** | None (stateless) | JSONL sessions + Markdown files |
| **Prompts** | Superforecaster | Same, plus market-specific context |

---

## Backend Implementation

### Directory Structure

```
backend/
├── app/
│   ├── services/
│   │   └── agent/
│   │       ├── __init__.py
│   │       ├── gateway.py          # Session coordinator + lane queue
│   │       ├── runner.py           # Agent runner (model, prompt, memory)
│   │       ├── loop.py             # Agentic loop (tool execution)
│   │       ├── memory.py           # JSONL + Markdown memory system
│   │       ├── context.py          # Context window guard + compaction
│   │       ├── tools/              # Agent tools
│   │       │   ├── __init__.py
│   │       │   ├── polymarket.py   # Market data, order execution
│   │       │   ├── research.py     # News, web search, RAG
│   │       │   ├── memory.py       # Read/write memory files
│   │       │   └── analytics.py    # Performance calculations
│   │       ├── providers/          # LLM providers
│   │       │   ├── __init__.py
│   │       │   ├── base.py
│   │       │   ├── openai.py
│   │       │   ├── anthropic.py
│   │       │   └── ollama.py
│   │       └── prompts/
│   │           ├── __init__.py
│   │           ├── system.py       # Dynamic system prompt builder
│   │           └── superforecaster.py
│   └── routers/
│       └── agents.py
├── data/
│   └── agents/
│       └── {agent_id}/
│           ├── sessions/
│           │   └── {session_id}.jsonl   # Full conversation history
│           └── memory/
│               ├── markets.md           # Market knowledge
│               ├── trades.md            # Trade history & lessons
│               └── strategies.md        # Strategy insights
```

### Core Components

#### 1. Gateway Server (Session Coordinator)

```python
# backend/app/services/agent/gateway.py

import asyncio
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Any
from uuid import UUID

@dataclass
class Task:
    """A task to be executed in a lane"""
    id: str
    agent_id: UUID
    func: Callable
    args: tuple
    kwargs: dict
    priority: int = 0

class LaneQueue:
    """
    Lane-based command queue for serial execution.
    Each agent session has its own lane - tasks execute serially within a lane.
    """

    def __init__(self):
        self._lanes: dict[UUID, asyncio.Queue] = defaultdict(asyncio.Queue)
        self._workers: dict[UUID, asyncio.Task] = {}
        self._results: dict[str, asyncio.Future] = {}

    async def enqueue(self, task: Task) -> Any:
        """Add task to agent's lane and wait for result"""
        future = asyncio.get_event_loop().create_future()
        self._results[task.id] = future

        await self._lanes[task.agent_id].put(task)
        self._ensure_worker(task.agent_id)

        return await future

    def _ensure_worker(self, agent_id: UUID):
        """Ensure a worker exists for this lane"""
        if agent_id not in self._workers or self._workers[agent_id].done():
            self._workers[agent_id] = asyncio.create_task(
                self._process_lane(agent_id)
            )

    async def _process_lane(self, agent_id: UUID):
        """Process tasks serially for a single agent"""
        queue = self._lanes[agent_id]
        while True:
            try:
                task = await asyncio.wait_for(queue.get(), timeout=60.0)
                try:
                    result = await task.func(*task.args, **task.kwargs)
                    self._results[task.id].set_result(result)
                except Exception as e:
                    self._results[task.id].set_exception(e)
                finally:
                    del self._results[task.id]
            except asyncio.TimeoutError:
                # No tasks for 60s, worker can exit
                break


class GatewayServer:
    """
    The coordinator - routes messages to correct sessions.
    Handles multiple overlapping requests via lane-based queuing.
    """

    def __init__(self):
        self.queue = LaneQueue()
        self.active_sessions: dict[UUID, "AgentSession"] = {}

    async def handle_request(
        self,
        agent_id: UUID,
        message: str,
        channel: str = "api"
    ) -> str:
        """Route request to agent's lane for serial processing"""
        from .runner import AgentRunner

        task = Task(
            id=f"{agent_id}-{asyncio.get_event_loop().time()}",
            agent_id=agent_id,
            func=self._execute_turn,
            args=(agent_id, message, channel),
            kwargs={}
        )

        return await self.queue.enqueue(task)

    async def _execute_turn(
        self,
        agent_id: UUID,
        message: str,
        channel: str
    ) -> str:
        """Execute a single agent turn (runs in agent's lane)"""
        runner = AgentRunner(agent_id)
        return await runner.run(message, channel)
```

#### 2. Agent Runner

```python
# backend/app/services/agent/runner.py

from uuid import UUID
from .memory import MemoryManager
from .context import ContextWindowGuard
from .loop import AgenticLoop
from .providers import get_provider

class AgentRunner:
    """
    Assembles and runs the agent for a single turn.
    - Resolves model (with fallback)
    - Builds system prompt (tools, skills, memory)
    - Loads session history
    - Guards context window
    """

    def __init__(self, agent_id: UUID):
        self.agent_id = agent_id
        self.memory = MemoryManager(agent_id)
        self.context_guard = ContextWindowGuard()

    async def run(self, user_message: str, channel: str) -> str:
        # Load agent config from DB
        agent = await self._load_agent()

        # 1. Model Resolution (with fallback chain)
        provider = await self._resolve_provider(agent)

        # 2. Load memory and session history
        memory_context = await self.memory.load_relevant(user_message)
        session_history = await self.memory.load_session()

        # 3. Build system prompt dynamically
        system_prompt = self._build_system_prompt(
            agent=agent,
            memory=memory_context,
            available_tools=self._get_tools(agent)
        )

        # 4. Context window guard - compact if needed
        messages = self.context_guard.prepare(
            system_prompt=system_prompt,
            history=session_history,
            user_message=user_message,
            max_tokens=provider.context_limit
        )

        # 5. Run agentic loop
        loop = AgenticLoop(
            provider=provider,
            tools=self._get_tools(agent),
            max_turns=20
        )

        response = await loop.run(messages)

        # 6. Persist to session
        await self.memory.append_to_session(user_message, response)

        return response.final_text

    async def _resolve_provider(self, agent):
        """Get provider with fallback chain"""
        providers = [
            (agent.llm_provider, agent.llm_model),
            ("openai", "gpt-4-turbo"),  # fallback 1
            ("openai", "gpt-3.5-turbo"), # fallback 2
        ]

        for provider_name, model in providers:
            try:
                provider = get_provider(provider_name, model)
                if await provider.health_check():
                    return provider
            except Exception:
                continue

        raise RuntimeError("All LLM providers unavailable")

    def _build_system_prompt(self, agent, memory, available_tools) -> str:
        """Dynamically assemble system prompt"""
        from .prompts import build_trading_agent_prompt

        return build_trading_agent_prompt(
            agent_name=agent.name,
            personality=agent.personality,
            memory_context=memory,
            tools=[t.description for t in available_tools],
            bot_config={
                "capital": agent.bot.current_capital,
                "mode": agent.bot.mode,
                "max_drawdown": agent.bot.max_drawdown_pct,
            }
        )
```

#### 3. Memory System (Unlimited Memory)

```python
# backend/app/services/agent/memory.py

import json
from pathlib import Path
from datetime import datetime
from uuid import UUID
from typing import Optional
import sqlite3

class MemoryManager:
    """
    Dual memory system:
    1. Session JSONL - full conversation history
    2. Memory Markdown - agent-written persistent knowledge

    Uses hybrid search (vector + keyword) for retrieval.
    Memory persists forever with no forgetting curve.
    """

    def __init__(self, agent_id: UUID):
        self.agent_id = agent_id
        self.base_path = Path(f"data/agents/{agent_id}")
        self.sessions_path = self.base_path / "sessions"
        self.memory_path = self.base_path / "memory"
        self._ensure_paths()
        self._init_search_db()

    def _ensure_paths(self):
        self.sessions_path.mkdir(parents=True, exist_ok=True)
        self.memory_path.mkdir(parents=True, exist_ok=True)

    def _init_search_db(self):
        """Initialize SQLite with FTS5 for hybrid search"""
        self.db = sqlite3.connect(self.base_path / "memory.db")
        self.db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                file_path,
                content,
                embedding,  -- stored as blob
                tokenize='porter'
            )
        """)

    # === Session Management ===

    async def load_session(self, session_id: Optional[str] = None) -> list[dict]:
        """Load session history from JSONL"""
        if session_id is None:
            session_id = self._get_current_session_id()

        session_file = self.sessions_path / f"{session_id}.jsonl"
        if not session_file.exists():
            return []

        messages = []
        with open(session_file, 'r') as f:
            for line in f:
                messages.append(json.loads(line))
        return messages

    async def append_to_session(
        self,
        user_message: str,
        response: "AgentResponse"
    ):
        """Append turn to session JSONL"""
        session_id = self._get_current_session_id()
        session_file = self.sessions_path / f"{session_id}.jsonl"

        turn = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_message": user_message,
            "tool_calls": [tc.dict() for tc in response.tool_calls],
            "tool_results": response.tool_results,
            "assistant_response": response.final_text,
        }

        with open(session_file, 'a') as f:
            f.write(json.dumps(turn) + "\n")

    # === Memory Files (Markdown) ===

    async def write_memory(self, filename: str, content: str):
        """
        Agent writes its own memory via standard file tool.
        No special memory API - just markdown files.
        """
        file_path = self.memory_path / filename
        with open(file_path, 'w') as f:
            f.write(content)

        # Update search index
        await self._index_memory_file(file_path)

    async def read_memory(self, filename: str) -> str:
        """Read a memory file"""
        file_path = self.memory_path / filename
        if file_path.exists():
            return file_path.read_text()
        return ""

    # === Hybrid Search ===

    async def load_relevant(self, query: str, k: int = 5) -> str:
        """
        Hybrid search: vector similarity + keyword matching.
        Returns relevant memory context for the query.
        """
        # Keyword search (FTS5)
        keyword_results = self._keyword_search(query, k)

        # Vector search (embeddings)
        vector_results = await self._vector_search(query, k)

        # Merge and deduplicate
        all_results = self._merge_results(keyword_results, vector_results)

        # Format as context
        context_parts = []
        for result in all_results[:k]:
            context_parts.append(f"## From {result['file']}\n{result['content']}")

        return "\n\n".join(context_parts)

    def _keyword_search(self, query: str, k: int) -> list[dict]:
        """FTS5 keyword search"""
        cursor = self.db.execute("""
            SELECT file_path, content, rank
            FROM memory_fts
            WHERE memory_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (query, k))

        return [
            {"file": row[0], "content": row[1], "score": row[2]}
            for row in cursor.fetchall()
        ]

    async def _vector_search(self, query: str, k: int) -> list[dict]:
        """Vector similarity search using embeddings"""
        from .providers import get_embedding_provider

        provider = get_embedding_provider()
        query_embedding = await provider.embed(query)

        # In production, use proper vector DB or SQLite vec extension
        # This is simplified for illustration
        cursor = self.db.execute("SELECT file_path, content, embedding FROM memory_fts")

        results = []
        for row in cursor.fetchall():
            if row[2]:  # has embedding
                similarity = self._cosine_similarity(query_embedding, row[2])
                results.append({
                    "file": row[0],
                    "content": row[1],
                    "score": similarity
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:k]

    # === Session Compaction ===

    async def compact_session(self, session_id: str):
        """
        When context is full, summarize older history.
        Called by ContextWindowGuard.
        """
        from .providers import get_provider

        session = await self.load_session(session_id)
        if len(session) < 10:
            return  # Nothing to compact

        # Keep recent 5 turns, summarize the rest
        to_summarize = session[:-5]
        to_keep = session[-5:]

        # Use LLM to summarize
        provider = get_provider("openai", "gpt-3.5-turbo")
        summary = await provider.generate(
            prompt=f"Summarize this conversation history concisely, preserving key decisions and context:\n\n{json.dumps(to_summarize)}",
            system_message="You are a conversation summarizer. Be concise but preserve important details."
        )

        # Write summary to memory file
        await self.write_memory(
            f"session_summaries/{session_id}.md",
            f"# Session Summary\n\n{summary.content}"
        )

        # Rewrite session with summary reference + recent turns
        session_file = self.sessions_path / f"{session_id}.jsonl"
        with open(session_file, 'w') as f:
            # First entry is summary reference
            f.write(json.dumps({
                "type": "summary_reference",
                "summary_file": f"session_summaries/{session_id}.md",
                "turns_summarized": len(to_summarize)
            }) + "\n")
            # Then recent turns
            for turn in to_keep:
                f.write(json.dumps(turn) + "\n")
```

#### 4. Agentic Loop

```python
# backend/app/services/agent/loop.py

from dataclasses import dataclass
from typing import Any

@dataclass
class ToolCall:
    name: str
    arguments: dict

@dataclass
class AgentResponse:
    final_text: str
    tool_calls: list[ToolCall]
    tool_results: list[Any]
    turns_used: int

class AgenticLoop:
    """
    Execute tool calls until final response or max turns.
    LLM response → tool call? → execute → add result → repeat
    """

    def __init__(self, provider, tools: list, max_turns: int = 20):
        self.provider = provider
        self.tools = {t.name: t for t in tools}
        self.max_turns = max_turns

    async def run(self, messages: list[dict]) -> AgentResponse:
        all_tool_calls = []
        all_tool_results = []
        turns = 0

        while turns < self.max_turns:
            turns += 1

            # Call LLM
            response = await self.provider.generate_with_tools(
                messages=messages,
                tools=[t.schema for t in self.tools.values()]
            )

            # Check for tool calls
            if not response.tool_calls:
                # Final response - no more tool calls
                return AgentResponse(
                    final_text=response.content,
                    tool_calls=all_tool_calls,
                    tool_results=all_tool_results,
                    turns_used=turns
                )

            # Execute tool calls
            for tc in response.tool_calls:
                tool = self.tools.get(tc.name)
                if not tool:
                    result = f"Error: Unknown tool {tc.name}"
                else:
                    try:
                        result = await tool.execute(**tc.arguments)
                    except Exception as e:
                        result = f"Error executing {tc.name}: {str(e)}"

                all_tool_calls.append(tc)
                all_tool_results.append(result)

                # Add to messages for next turn
                messages.append({
                    "role": "assistant",
                    "tool_calls": [tc.dict()]
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": str(result)
                })

        # Hit max turns
        return AgentResponse(
            final_text="[Max turns reached]",
            tool_calls=all_tool_calls,
            tool_results=all_tool_results,
            turns_used=turns
        )
```

#### 5. Context Window Guard

```python
# backend/app/services/agent/context.py

import tiktoken

class ContextWindowGuard:
    """
    Ensures context fits within model limits.
    Triggers compaction when context is almost full.
    """

    def __init__(self, buffer_tokens: int = 4000):
        self.buffer = buffer_tokens  # Reserve for response
        self.encoder = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        return len(self.encoder.encode(text))

    def prepare(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
        max_tokens: int
    ) -> list[dict]:
        """
        Prepare messages for LLM, compacting if needed.
        Returns messages that fit within context limit.
        """
        available = max_tokens - self.buffer

        # Calculate current usage
        system_tokens = self.count_tokens(system_prompt)
        user_tokens = self.count_tokens(user_message)
        history_tokens = sum(
            self.count_tokens(str(m)) for m in history
        )

        total = system_tokens + user_tokens + history_tokens

        if total <= available:
            # Fits! Return as-is
            return self._format_messages(system_prompt, history, user_message)

        # Need to compact - trigger async compaction
        # For now, truncate oldest messages
        while history and total > available:
            removed = history.pop(0)
            total -= self.count_tokens(str(removed))

        return self._format_messages(system_prompt, history, user_message)

    def _format_messages(
        self,
        system: str,
        history: list,
        user_msg: str
    ) -> list[dict]:
        messages = [{"role": "system", "content": system}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_msg})
        return messages
```

#### 6. Agent Tools

```python
# backend/app/services/agent/tools/polymarket.py

from dataclasses import dataclass

@dataclass
class Tool:
    name: str
    description: str
    schema: dict

    async def execute(self, **kwargs) -> Any:
        raise NotImplementedError

class GetMarketsToool(Tool):
    name = "get_markets"
    description = "Fetch current tradeable markets from Polymarket"
    schema = {
        "type": "function",
        "function": {
            "name": "get_markets",
            "description": "Get list of active prediction markets",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Filter by category"},
                    "limit": {"type": "integer", "default": 20}
                }
            }
        }
    }

    async def execute(self, category: str = None, limit: int = 20):
        # Use existing markets service
        from app.services.markets import MarketsService
        return await MarketsService().get_markets(category=category, limit=limit)


class PlaceOrderTool(Tool):
    name = "place_order"
    description = "Place a trade order on Polymarket"
    schema = {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": "Execute a trade on a prediction market",
            "parameters": {
                "type": "object",
                "properties": {
                    "market_id": {"type": "string"},
                    "side": {"type": "string", "enum": ["BUY", "SELL"]},
                    "outcome": {"type": "string"},
                    "size": {"type": "number"},
                    "price": {"type": "number"}
                },
                "required": ["market_id", "side", "outcome", "size"]
            }
        }
    }

    async def execute(self, market_id: str, side: str, outcome: str, size: float, price: float = None):
        from app.services.trading import TradingService
        return await TradingService().place_order(
            market_id=market_id,
            side=side,
            outcome=outcome,
            size=size,
            price=price
        )


class WriteMemoryTool(Tool):
    """
    Agent writes its own memories - no special API.
    Just markdown files in memory/ folder.
    """
    name = "write_memory"
    description = "Write knowledge to persistent memory for future reference"
    schema = {
        "type": "function",
        "function": {
            "name": "write_memory",
            "description": "Save important information to memory",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "File to write (e.g., 'markets.md', 'trades.md')"
                    },
                    "content": {
                        "type": "string",
                        "description": "Markdown content to write"
                    }
                },
                "required": ["filename", "content"]
            }
        }
    }

    def __init__(self, memory_manager):
        self.memory = memory_manager

    async def execute(self, filename: str, content: str):
        await self.memory.write_memory(filename, content)
        return f"Memory saved to {filename}"


class SearchMemoryTool(Tool):
    name = "search_memory"
    description = "Search through past memories and knowledge"
    schema = {
        "type": "function",
        "function": {
            "name": "search_memory",
            "description": "Search memories using semantic + keyword matching",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"]
            }
        }
    }

    def __init__(self, memory_manager):
        self.memory = memory_manager

    async def execute(self, query: str):
        return await self.memory.load_relevant(query)


class GetNewsTool(Tool):
    name = "get_news"
    description = "Fetch recent news articles on a topic"
    schema = {
        "type": "function",
        "function": {
            "name": "get_news",
            "description": "Get recent news for market research",
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {"type": "string"},
                    "limit": {"type": "integer", "default": 5}
                },
                "required": ["keywords"]
            }
        }
    }

    async def execute(self, keywords: str, limit: int = 5):
        from app.services.news import NewsService
        return await NewsService().search(keywords, limit)
```

### Database Models (Simplified)

Since agents write their own memories to files, we only need minimal DB tracking:

```python
# backend/app/models/agent.py

class Agent(Base):
    """Trading agent configuration"""
    __tablename__ = "agents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str]
    bot_id: Mapped[UUID] = mapped_column(ForeignKey("bots.id"))

    # LLM Configuration
    llm_provider: Mapped[str] = mapped_column(default="openai")
    llm_model: Mapped[str] = mapped_column(default="gpt-4-turbo")

    # Personality/Strategy
    personality: Mapped[str] = mapped_column(default="superforecaster")
    # superforecaster, aggressive, conservative, contrarian

    # State
    is_active: Mapped[bool] = mapped_column(default=False)
    current_session_id: Mapped[Optional[str]]

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    last_active_at: Mapped[Optional[datetime]]

    # Relationships
    bot: Mapped["Bot"] = relationship(back_populates="agents")


# Note: No AIPrediction table - predictions are stored in session JSONL
# and agent's memory markdown files. This keeps the source of truth
# in the agent's own memory system.
```

### API Endpoints

```python
# backend/app/routers/agents.py

from fastapi import APIRouter, Depends
from uuid import UUID

router = APIRouter(prefix="/agents", tags=["agents"])

@router.post("/bots/{bot_id}/agents")
async def create_agent(bot_id: UUID, data: AgentCreate):
    """Create a new trading agent for a bot"""
    pass

@router.post("/{agent_id}/message")
async def send_message(agent_id: UUID, message: MessageInput):
    """
    Send a message to the agent (main interaction endpoint).
    Routes through Gateway Server for serial execution.
    """
    from app.services.agent.gateway import gateway
    response = await gateway.handle_request(
        agent_id=agent_id,
        message=message.content,
        channel="api"
    )
    return {"response": response}

@router.post("/{agent_id}/trade-cycle")
async def run_trade_cycle(agent_id: UUID):
    """
    Trigger one autonomous trading cycle.
    Agent analyzes markets, makes predictions, executes trades.
    """
    message = """
    Analyze current markets and execute your best trade opportunity.
    Follow your trading strategy and document your reasoning.
    Update your memory with any learnings.
    """
    from app.services.agent.gateway import gateway
    response = await gateway.handle_request(
        agent_id=agent_id,
        message=message,
        channel="cron"
    )
    return {"response": response}

@router.get("/{agent_id}/memory")
async def get_agent_memory(agent_id: UUID):
    """Get agent's memory files (for dashboard display)"""
    from app.services.agent.memory import MemoryManager
    memory = MemoryManager(agent_id)
    return {
        "markets": await memory.read_memory("markets.md"),
        "trades": await memory.read_memory("trades.md"),
        "strategies": await memory.read_memory("strategies.md"),
    }

@router.get("/{agent_id}/sessions")
async def get_agent_sessions(agent_id: UUID, limit: int = 10):
    """Get recent session summaries"""
    pass

@router.get("/{agent_id}/session/{session_id}")
async def get_session_transcript(agent_id: UUID, session_id: str):
    """Get full session transcript (JSONL content)"""
    from app.services.agent.memory import MemoryManager
    memory = MemoryManager(agent_id)
    return await memory.load_session(session_id)
```

---

## LLM Provider Abstraction

```python
# backend/app/services/agent/providers/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

@dataclass
class LLMResponse:
    content: str
    tool_calls: list["ToolCall"]
    model: str
    tokens_used: int
    latency_ms: float

class BaseLLMProvider(ABC):
    """Abstract base for all LLM providers"""

    name: str
    context_limit: int

    @abstractmethod
    async def generate(
        self,
        messages: list[dict],
        system_message: Optional[str] = None
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict]
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        pass


# backend/app/services/agent/providers/openai.py

from openai import AsyncOpenAI

class OpenAIProvider(BaseLLMProvider):
    name = "openai"

    MODELS = {
        "gpt-4-turbo": 128000,
        "gpt-4": 8192,
        "gpt-3.5-turbo": 16385,
    }

    def __init__(self, model: str = "gpt-4-turbo"):
        self.model = model
        self.context_limit = self.MODELS.get(model, 8192)
        self.client = AsyncOpenAI()

    async def generate_with_tools(self, messages, tools) -> LLMResponse:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        # ... parse response
        return LLMResponse(...)


# backend/app/services/agent/providers/anthropic.py

from anthropic import AsyncAnthropic

class AnthropicProvider(BaseLLMProvider):
    name = "anthropic"

    MODELS = {
        "claude-3-opus-20240229": 200000,
        "claude-3-sonnet-20240229": 200000,
        "claude-3-haiku-20240307": 200000,
    }

    def __init__(self, model: str = "claude-3-sonnet-20240229"):
        self.model = model
        self.context_limit = self.MODELS.get(model, 200000)
        self.client = AsyncAnthropic()

    async def generate_with_tools(self, messages, tools) -> LLMResponse:
        response = await self.client.messages.create(
            model=self.model,
            messages=messages,
            tools=tools,
            max_tokens=4096
        )
        # ... parse response
        return LLMResponse(...)


# Factory function
def get_provider(provider: str, model: str) -> BaseLLMProvider:
    if provider == "openai":
        return OpenAIProvider(model)
    elif provider == "anthropic":
        return AnthropicProvider(model)
    elif provider == "ollama":
        return OllamaProvider(model)
    raise ValueError(f"Unknown provider: {provider}")
```

---

## Frontend Integration

### New Pages

| Route | Description |
|-------|-------------|
| `/agents` | List all agents with status and last activity |
| `/agents/create` | Create new agent (select bot, LLM, personality) |
| `/agents/[id]` | Agent detail - memory, sessions, live chat |
| `/agents/[id]/memory` | Browse agent's memory files |
| `/agents/[id]/sessions` | Session history with transcripts |
| `/agents/leaderboard` | Compare agents by P&L, accuracy |

### Components

```
frontend/src/components/agents/
├── agent-card.tsx           # Agent status card
├── agent-form.tsx           # Create/edit form
├── agent-chat.tsx           # Live interaction with agent
├── memory-viewer.tsx        # Browse memory/*.md files
├── session-transcript.tsx   # View JSONL session history
├── tool-call-display.tsx    # Show tool calls + results
└── leaderboard-table.tsx    # Agent comparison
```

### API Client

```typescript
// frontend/src/lib/api/agents.ts

export const agentsApi = {
  list: (botId?: string) =>
    api.get<Agent[]>('/agents', { params: { bot_id: botId } }),

  create: (botId: string, data: AgentCreate) =>
    api.post<Agent>(`/bots/${botId}/agents`, data),

  sendMessage: (agentId: string, message: string) =>
    api.post<{ response: string }>(`/agents/${agentId}/message`, { content: message }),

  runTradeCycle: (agentId: string) =>
    api.post<{ response: string }>(`/agents/${agentId}/trade-cycle`),

  getMemory: (agentId: string) =>
    api.get<AgentMemory>(`/agents/${agentId}/memory`),

  getSessions: (agentId: string, limit?: number) =>
    api.get<Session[]>(`/agents/${agentId}/sessions`, { params: { limit } }),

  getSessionTranscript: (agentId: string, sessionId: string) =>
    api.get<SessionTurn[]>(`/agents/${agentId}/session/${sessionId}`),
};
```

---

## Implementation Roadmap

### Phase 1: Core Infrastructure (Week 1)
- [ ] Gateway Server with lane-based queue
- [ ] Memory Manager (JSONL + Markdown)
- [ ] LLM Provider abstraction (OpenAI first)
- [ ] Agent database model
- [ ] Basic API endpoints

### Phase 2: Agentic Loop & Tools (Week 2)
- [ ] Agentic loop with tool execution
- [ ] Context window guard + compaction
- [ ] Trading tools (get markets, place order)
- [ ] Memory tools (read/write/search)
- [ ] Research tools (news, web search)

### Phase 3: Prompts & Trading Logic (Week 3)
- [ ] Superforecaster system prompt
- [ ] Dynamic prompt builder
- [ ] Hybrid search (FTS5 + embeddings)
- [ ] Session compaction
- [ ] Autonomous trade cycle

### Phase 4: Frontend (Week 4)
- [ ] Agent list and creation pages
- [ ] Live chat interface
- [ ] Memory viewer
- [ ] Session transcript viewer
- [ ] Leaderboard

### Phase 5: Multi-LLM & Polish (Week 5)
- [ ] Anthropic (Claude) provider
- [ ] Ollama (local) provider
- [ ] Provider fallback chain
- [ ] Performance optimization
- [ ] Documentation

---

## Configuration

### Environment Variables

```bash
# .env additions for AI agents

# LLM Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://localhost:11434

# News/Research
NEWSAPI_API_KEY=...

# Agent Storage
AGENT_DATA_DIR=./data/agents

# Defaults
DEFAULT_LLM_PROVIDER=openai
DEFAULT_LLM_MODEL=gpt-4-turbo
DEFAULT_MAX_TURNS=20
```

---

## Key Architectural Decisions

| Decision | Rationale |
|----------|-----------|
| **Single agent per bot** | Avoids multi-agent coordination failures |
| **Lane-based queue** | Serial by default prevents race conditions |
| **JSONL sessions** | Full history, easy to parse, compactable |
| **Markdown memory** | Agent writes own knowledge, human-readable |
| **Hybrid search** | Vector (semantic) + FTS5 (keyword) = best recall |
| **No forgetting** | Memory persists forever, equal weight |
| **File-based memory** | Simple, portable, versionable (git) |
| **Context compaction** | Summarize old history, keep recent detail |

---

## Sources

- [Cognition: Don't Build Multi-Agents](https://cognition.ai/blog/dont-build-multi-agents)
- [Hesamation: Clawdbot Architecture Analysis](https://x.com/hesamation/status/2017038553058857413)
- [Polymarket/agents Repository](https://github.com/Polymarket/agents)
- [Mem0: Universal Memory Layer](https://github.com/mem0ai/mem0)
