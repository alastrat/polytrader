"""
Agent Runner - Assembles and runs the agent for a single turn.

Components:
1. Model Resolver - Picks model with fallback chain
2. System Prompt Builder - Assembles prompt with tools, skills, memory
3. Session History Loader - Loads from JSONL
4. Context Window Guard - Compacts if needed
5. Tool Registry - Manages and executes tools

Based on Clawdbot architecture where the Agent Runner is the
core component that brings everything together.
"""

import json
import logging
import re
from contextlib import asynccontextmanager
from typing import Any, Callable, Optional
from uuid import UUID

from src.agent.memory.manager import MemoryManager
from src.agent.providers import get_provider, LLMResponse, ToolCall
from src.agent.providers.base import BaseLLMProvider
from src.agent.tools import (
    ToolRegistry,
    ToolResult,
    create_memory_tools,
    create_trading_tools,
    create_research_tools,
)
from src.agent.prompts import PromptBuilder
from src.config import settings

logger = logging.getLogger(__name__)


class AgentRunner:
    """
    Assembles and runs the agent for a single turn.

    This is where the actual AI comes in:
    - Figures out which model to use
    - Picks API key (with fallback)
    - Assembles system prompt with tools, skills, memory
    - Adds session history
    - Guards context window
    - Runs the agentic loop with tool execution
    """

    # Provider fallback chain - used when rate limits or errors occur
    PROVIDER_FALLBACKS = [
        ("groq", "llama-3.1-8b-instant"),  # Fast, smaller model first
        ("groq", "llama-3.3-70b-versatile"),
        ("openai", "gpt-4-turbo"),
        ("openai", "gpt-3.5-turbo"),
        ("anthropic", "claude-3-5-sonnet-20241022"),
        ("ollama", "llama3"),  # Local fallback (no API key needed)
    ]

    def __init__(
        self,
        agent_id: UUID,
        bot_id: UUID,
        session_id: Optional[str] = None,
        db_session_factory: Optional[Callable] = None,
        polymarket_client: Optional[Any] = None,
    ):
        self.agent_id = agent_id
        self.bot_id = bot_id
        self.session_id = session_id
        self.memory = MemoryManager(agent_id, session_id)
        self._agent_config = None
        self._provider = None
        self._current_fallback_index = 0
        self._tool_registry: Optional[ToolRegistry] = None
        self._db_factory = db_session_factory
        self._polymarket_client = polymarket_client

    async def run(self, user_message: str, channel: str = "api") -> str:
        """
        Execute a single agent turn.

        Args:
            user_message: The user's message
            channel: Source channel (api, cron, websocket)

        Returns:
            The agent's response text
        """
        # 1. Load agent config from database
        agent_config = await self._load_agent_config()

        # 2. Resolve provider (with fallback chain)
        provider = await self._resolve_provider(agent_config)

        # 3. Initialize tools
        await self._initialize_tools()

        # 4. Context Window Guard - compact if approaching limit
        await self._check_and_compact_context(provider)

        # 5. Load memory and session history
        memory_context = await self.memory.load_relevant(user_message)
        session_history = await self.memory.load_session()

        # 5. Build system prompt
        system_prompt = self._build_system_prompt(
            agent_config=agent_config,
            memory_context=memory_context,
        )

        # 6. Prepare messages with context window guard
        messages = self._prepare_messages(
            system_prompt=system_prompt,
            session_history=session_history,
            user_message=user_message,
            max_tokens=provider.context_limit,
        )

        # 7. Get available tools as schemas
        tools = self._get_tools(agent_config)

        # 8. Run agentic loop
        response = await self._run_agentic_loop(
            provider=provider,
            messages=messages,
            tools=tools,
            max_turns=settings.agent_max_turns,
        )

        # 9. Persist to session
        await self.memory.append_to_session(
            user_message=user_message,
            assistant_response=response.final_text,
            tool_calls=[tc.dict() for tc in response.tool_calls],
            tool_results=response.tool_results,
        )

        return response.final_text

    async def _initialize_tools(self) -> None:
        """Initialize the tool registry with all available tools."""
        if self._tool_registry is not None:
            return

        self._tool_registry = ToolRegistry()

        # Register memory tools
        memory_tools = create_memory_tools(self.memory)
        for tool in memory_tools:
            self._tool_registry.register(tool)

        # Register trading tools (if db factory available)
        if self._db_factory:
            trading_tools = create_trading_tools(
                db_session_factory=self._db_factory,
                bot_id=self.bot_id,
                polymarket_client=self._polymarket_client,
            )
            for tool in trading_tools:
                self._tool_registry.register(tool)

        # Register research tools
        news_api_key = getattr(settings, 'news_api_key', None)
        research_tools = create_research_tools(news_api_key)
        for tool in research_tools:
            self._tool_registry.register(tool)

        logger.info(
            f"Initialized {len(self._tool_registry.list_names())} tools: "
            f"{', '.join(self._tool_registry.list_names())}"
        )

    async def _check_and_compact_context(self, provider: BaseLLMProvider) -> None:
        """
        Context Window Guard - check and compact if needed.

        If the session is approaching the context limit, triggers
        LLM-powered summarization to compress older history.
        """
        # Use 80% of context limit as threshold, reserve 20% for response
        needs_compaction = await self.memory.check_context_limit(
            max_tokens=provider.context_limit,
            threshold_pct=0.8,
        )

        if needs_compaction:
            logger.info(
                f"Context limit approaching for agent {self.agent_id}, "
                "triggering compaction"
            )
            await self.memory.compact_session(
                llm_provider=provider,
                keep_recent=10,  # Keep last 10 turns in full detail
            )

    async def _load_agent_config(self) -> dict:
        """Load agent configuration from database."""
        if self._agent_config:
            return self._agent_config

        # Try to load from database if factory available
        if self._db_factory:
            try:
                async with self._db_factory() as db:
                    from sqlalchemy import select
                    from src.db.models import Agent, BotConfig

                    # Load agent
                    result = await db.execute(
                        select(Agent).where(Agent.id == self.agent_id)
                    )
                    agent = result.scalar_one_or_none()

                    if agent:
                        # Load associated bot config
                        bot_result = await db.execute(
                            select(BotConfig).where(BotConfig.id == self.bot_id)
                        )
                        bot = bot_result.scalar_one_or_none()

                        self._agent_config = {
                            "name": agent.name,
                            "llm_provider": agent.llm_provider,
                            "llm_model": agent.llm_model,
                            "personality": agent.personality,
                            "custom_instructions": agent.custom_instructions,
                            "config": agent.config or {},
                            "bot": {
                                "current_capital": float(bot.current_capital) if bot else 1000.0,
                                "mode": bot.mode if bot else "paper",
                                "max_drawdown_pct": float(bot.max_drawdown_pct) if bot else 20.0,
                                "name": bot.name if bot else "Unknown Bot",
                            } if bot else {
                                "current_capital": 1000.0,
                                "mode": "paper",
                                "max_drawdown_pct": 20.0,
                            }
                        }

                        logger.info(
                            f"Loaded config for agent {agent.name} "
                            f"({agent.llm_provider}/{agent.llm_model})"
                        )
                        return self._agent_config

            except Exception as e:
                logger.warning(f"Failed to load agent config from database: {e}")

        # Fallback to default config
        self._agent_config = {
            "name": "Trading Agent",
            "llm_provider": settings.default_llm_provider,
            "llm_model": settings.default_llm_model,
            "personality": "superforecaster",
            "custom_instructions": None,
            "bot": {
                "current_capital": 1000,
                "mode": "paper",
                "max_drawdown_pct": 20,
            }
        }

        return self._agent_config

    async def _resolve_provider(self, agent_config: dict) -> BaseLLMProvider:
        """
        Resolve the LLM provider with fallback chain.

        If the primary provider fails, tries fallbacks.
        """
        if self._provider:
            return self._provider

        provider_name = agent_config.get("llm_provider", "openai")
        model = agent_config.get("llm_model", "gpt-4-turbo")

        # Build fallback chain starting with configured provider
        fallbacks = [(provider_name, model)] + [
            fb for fb in self.PROVIDER_FALLBACKS
            if fb != (provider_name, model)
        ]

        for idx, (prov, mod) in enumerate(fallbacks):
            try:
                provider = get_provider(prov, mod)
                if await provider.health_check():
                    logger.info(f"Using {prov}/{mod} for agent {self.agent_id}")
                    self._provider = provider
                    self._current_fallback_index = idx
                    return provider
            except Exception as e:
                logger.warning(f"Provider {prov}/{mod} unavailable: {e}")
                continue

        raise RuntimeError("No LLM providers available")

    async def _switch_to_fallback_provider(self, agent_config: dict) -> Optional[BaseLLMProvider]:
        """
        Switch to the next available provider in the fallback chain.

        Called when rate limits or errors occur with the current provider.
        Returns None if no more fallbacks available.
        """
        provider_name = agent_config.get("llm_provider", "openai")
        model = agent_config.get("llm_model", "gpt-4-turbo")

        # Build same fallback chain
        fallbacks = [(provider_name, model)] + [
            fb for fb in self.PROVIDER_FALLBACKS
            if fb != (provider_name, model)
        ]

        # Start from next provider after current
        start_idx = self._current_fallback_index + 1

        for idx in range(start_idx, len(fallbacks)):
            prov, mod = fallbacks[idx]
            try:
                provider = get_provider(prov, mod)
                if await provider.health_check():
                    logger.info(
                        f"Switched to fallback provider {prov}/{mod} "
                        f"for agent {self.agent_id}"
                    )
                    self._provider = provider
                    self._current_fallback_index = idx
                    return provider
            except Exception as e:
                logger.warning(f"Fallback provider {prov}/{mod} unavailable: {e}")
                continue

        logger.error("No more fallback providers available")
        return None

    def _build_system_prompt(
        self,
        agent_config: dict,
        memory_context: str,
    ) -> str:
        """
        Dynamically assemble the system prompt using PromptBuilder.

        Includes:
        - Base personality/role
        - Available tools description
        - Relevant memory context
        - Bot configuration
        - Custom instructions
        """
        agent_name = agent_config.get("name", "Trading Agent")
        personality = agent_config.get("personality", "superforecaster")
        bot_config = agent_config.get("bot", {})
        custom_instructions = agent_config.get("custom_instructions")

        # Get tools for prompt (descriptions only)
        tools = []
        if self._tool_registry:
            tools = self._tool_registry.get_all()

        # Use PromptBuilder for clean assembly
        builder = PromptBuilder(
            personality=personality,
            agent_name=agent_name,
        )

        return builder.build(
            bot_config=bot_config,
            tools=tools,
            memory_context=memory_context,
            custom_instructions=custom_instructions,
        )

    def _prepare_messages(
        self,
        system_prompt: str,
        session_history: list[dict],
        user_message: str,
        max_tokens: int,
    ) -> list[dict]:
        """
        Prepare messages for LLM, with context window management.

        If context would exceed limit, triggers compaction.
        """
        # Estimate tokens (rough: 4 chars per token)
        def estimate_tokens(text: str) -> int:
            return len(text) // 4

        buffer_tokens = 4000  # Reserve for response
        available = max_tokens - buffer_tokens

        system_tokens = estimate_tokens(system_prompt)
        user_tokens = estimate_tokens(user_message)

        # Convert session history to messages
        history_messages = []
        history_tokens = 0

        for turn in session_history:
            # Skip summary references for now
            if turn.get("type") == "summary_reference":
                continue

            if turn.get("user_message"):
                msg_tokens = estimate_tokens(turn["user_message"])
                history_messages.append({
                    "role": "user",
                    "content": turn["user_message"],
                })
                history_tokens += msg_tokens

            if turn.get("assistant_response"):
                msg_tokens = estimate_tokens(turn["assistant_response"])
                history_messages.append({
                    "role": "assistant",
                    "content": turn["assistant_response"],
                })
                history_tokens += msg_tokens

        total = system_tokens + user_tokens + history_tokens

        # If over limit, truncate oldest messages
        while history_messages and total > available:
            removed = history_messages.pop(0)
            total -= estimate_tokens(removed.get("content", ""))

        # Build final messages
        messages = [
            {"role": "system", "content": system_prompt},
            *history_messages,
            {"role": "user", "content": user_message},
        ]

        return messages

    def _get_tools(self, agent_config: dict) -> list[dict]:
        """Get available tools for the agent from the registry."""
        if self._tool_registry is None:
            return []

        # Get all tool schemas from registry
        return self._tool_registry.get_schemas()

    def _parse_text_function_calls(self, content: str) -> tuple[list[ToolCall], str]:
        """
        Parse text-based function calls from Llama model output.

        Llama models sometimes output function calls as text like:
        <function=tool_name>{"arg": "value"}</function>

        Returns:
            Tuple of (list of ToolCall objects, cleaned content without function tags)
        """
        if not content:
            return [], ""

        # Pattern to match <function=name>{args}</function> or <function=name>args</function>
        pattern = r'<function=(\w+)>\s*(\{[^}]*\}|[^<]*)\s*</function>'

        tool_calls = []
        call_id = 0

        for match in re.finditer(pattern, content, re.DOTALL):
            func_name = match.group(1)
            args_str = match.group(2).strip()

            # Parse arguments
            try:
                if args_str.startswith('{'):
                    args = json.loads(args_str)
                else:
                    # Handle simple string arguments
                    args = {"input": args_str} if args_str else {}
            except json.JSONDecodeError:
                # Try to fix common JSON issues
                try:
                    # Replace single quotes with double quotes
                    fixed = args_str.replace("'", '"')
                    args = json.loads(fixed)
                except json.JSONDecodeError:
                    args = {"raw": args_str}

            tool_calls.append(ToolCall(
                id=f"text_call_{call_id}",
                name=func_name,
                arguments=args,
            ))
            call_id += 1

        # Remove function tags from content to get clean response
        clean_content = re.sub(pattern, '', content, flags=re.DOTALL).strip()

        return tool_calls, clean_content

    def _is_rate_limit_error(self, error: Exception) -> bool:
        """Check if an error is a rate limit error."""
        error_str = str(error).lower()
        return (
            "rate_limit" in error_str or
            "429" in error_str or
            "rate limit" in error_str or
            "too many requests" in error_str or
            "tokens per" in error_str
        )

    async def _run_agentic_loop(
        self,
        provider: BaseLLMProvider,
        messages: list[dict],
        tools: list[dict],
        max_turns: int = 20,
    ) -> "AgentResponse":
        """
        Run the agentic loop until completion or max turns.

        Loop: LLM response → tool call? → execute → add result → repeat
        Handles rate limits by switching to fallback providers.
        """
        all_tool_calls = []
        all_tool_results = []
        turns = 0
        current_provider = provider

        while turns < max_turns:
            turns += 1

            # Call LLM with tools - with rate limit handling
            try:
                response = await current_provider.generate_with_tools(
                    messages=messages,
                    tools=tools,
                )
            except Exception as e:
                if self._is_rate_limit_error(e):
                    logger.warning(
                        f"Rate limit hit for {current_provider.name}, "
                        f"attempting fallback: {e}"
                    )
                    # Try to switch to fallback provider
                    agent_config = await self._load_agent_config()
                    fallback = await self._switch_to_fallback_provider(agent_config)
                    if fallback:
                        current_provider = fallback
                        # Retry this turn with new provider
                        turns -= 1
                        continue
                    else:
                        # No fallbacks available
                        return AgentResponse(
                            final_text=(
                                "I apologize, but I'm experiencing rate limits across "
                                "all available AI providers. Please try again in a few minutes."
                            ),
                            tool_calls=all_tool_calls,
                            tool_results=all_tool_results,
                            turns_used=turns,
                        )
                else:
                    # Non-rate-limit error, re-raise
                    raise

            # Check for structured tool calls first
            tool_calls_to_process = list(response.tool_calls) if response.tool_calls else []
            response_content = response.content or ""

            # If no structured tool calls, check for text-based function calls
            # (common with Llama models that output <function=...> tags)
            if not tool_calls_to_process and response_content:
                text_tool_calls, clean_content = self._parse_text_function_calls(response_content)
                if text_tool_calls:
                    tool_calls_to_process = text_tool_calls
                    response_content = clean_content
                    logger.info(f"Parsed {len(text_tool_calls)} text-based function call(s)")

            # If still no tool calls, this is the final response
            if not tool_calls_to_process:
                return AgentResponse(
                    final_text=response_content,
                    tool_calls=all_tool_calls,
                    tool_results=all_tool_results,
                    turns_used=turns,
                )

            # Build assistant message with all tool calls
            tool_calls_for_msg = []
            for tc in tool_calls_to_process:
                tool_calls_for_msg.append({
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments) if isinstance(tc.arguments, dict) else str(tc.arguments),
                    }
                })

            # Add assistant message with all tool calls
            assistant_msg = {
                "role": "assistant",
                "content": response_content,
                "tool_calls": tool_calls_for_msg,
            }
            messages.append(assistant_msg)

            # Execute tool calls and add results
            for tc in tool_calls_to_process:
                result = await self._execute_tool(tc)

                all_tool_calls.append(tc)
                all_tool_results.append(result)

                # Add tool result message
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": str(result),
                })

            logger.info(f"Turn {turns}: executed {len(tool_calls_to_process)} tool(s)")

        # Hit max turns
        return AgentResponse(
            final_text="[Max turns reached without final response]",
            tool_calls=all_tool_calls,
            tool_results=all_tool_results,
            turns_used=turns,
        )

    async def _execute_tool(self, tool_call: ToolCall) -> str:
        """Execute a single tool call through the registry."""
        name = tool_call.name
        args = tool_call.arguments

        logger.info(f"Executing tool: {name} with args: {args}")

        if self._tool_registry is None:
            return f"Error: Tool registry not initialized"

        try:
            # Execute through registry
            result = await self._tool_registry.execute(name, **args)

            if result.success:
                return str(result.data) if result.data else "Success"
            else:
                return f"Error: {result.error}"

        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return f"Error executing {name}: {str(e)}"


class AgentResponse:
    """Response from an agent turn."""

    def __init__(
        self,
        final_text: str,
        tool_calls: list[ToolCall],
        tool_results: list[Any],
        turns_used: int,
    ):
        self.final_text = final_text
        self.tool_calls = tool_calls
        self.tool_results = tool_results
        self.turns_used = turns_used
