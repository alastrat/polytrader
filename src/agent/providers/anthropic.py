"""
Anthropic Claude LLM Provider.

Supports:
- Claude 3 Opus (200k context)
- Claude 3 Sonnet (200k context)
- Claude 3 Haiku (200k context)

Features:
- Tool use
- Streaming responses
- Extended thinking
"""

import json
import logging
import os
import time
from typing import AsyncIterator, Optional

from src.agent.providers.base import BaseLLMProvider, LLMResponse, ToolCall

logger = logging.getLogger(__name__)


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider."""

    name = "anthropic"
    supports_tools = True
    supports_streaming = True
    supports_vision = True

    MODELS = {
        "claude-3-opus-20240229": 200000,
        "claude-3-sonnet-20240229": 200000,
        "claude-3-haiku-20240307": 200000,
        "claude-3-5-sonnet-20241022": 200000,
    }

    def __init__(self, model: str = "claude-3-5-sonnet-20241022"):
        self.model = model
        self.context_limit = self.MODELS.get(model, 200000)
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self._client = None

    @property
    def client(self):
        """Lazy load Anthropic client."""
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "anthropic package not installed. "
                    "Install with: pip install anthropic"
                )
        return self._client

    def _convert_messages(self, messages: list[dict]) -> tuple[str, list[dict]]:
        """
        Convert OpenAI-style messages to Anthropic format.

        Anthropic uses separate system parameter and different message format.
        """
        system_message = ""
        converted = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                system_message = content
            elif role == "assistant":
                converted.append({"role": "assistant", "content": content})
            elif role == "user":
                converted.append({"role": "user", "content": content})
            elif role == "tool":
                # Anthropic handles tool results differently
                converted.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg.get("tool_call_id", ""),
                        "content": content,
                    }]
                })

        return system_message, converted

    def _convert_tools(self, tools: list[dict]) -> list[dict]:
        """Convert OpenAI tool format to Anthropic format."""
        converted = []

        for tool in tools:
            if tool.get("type") == "function":
                func = tool.get("function", {})
                converted.append({
                    "name": func.get("name", ""),
                    "description": func.get("description", ""),
                    "input_schema": func.get("parameters", {}),
                })

        return converted

    async def generate(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response from Claude."""
        start_time = time.time()

        system_message, converted_messages = self._convert_messages(messages)

        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_message,
                messages=converted_messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )

            latency_ms = (time.time() - start_time) * 1000

            # Extract text content
            content = ""
            for block in response.content:
                if hasattr(block, "text"):
                    content += block.text

            return LLMResponse(
                content=content,
                tool_calls=[],
                model=response.model,
                tokens_used=(
                    response.usage.input_tokens + response.usage.output_tokens
                ),
                prompt_tokens=response.usage.input_tokens,
                completion_tokens=response.usage.output_tokens,
                latency_ms=latency_ms,
                finish_reason=response.stop_reason or "end_turn",
            )

        except Exception as e:
            logger.error(f"Anthropic generation failed: {e}")
            raise

    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """Generate with tool use."""
        start_time = time.time()

        system_message, converted_messages = self._convert_messages(messages)
        converted_tools = self._convert_tools(tools)

        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_message,
                messages=converted_messages,
                tools=converted_tools,
                tool_choice={"type": tool_choice} if tool_choice != "auto" else {"type": "auto"},
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )

            latency_ms = (time.time() - start_time) * 1000

            # Parse content and tool calls
            content = ""
            tool_calls = []

            for block in response.content:
                if hasattr(block, "text"):
                    content += block.text
                elif hasattr(block, "type") and block.type == "tool_use":
                    tool_calls.append(ToolCall(
                        id=block.id,
                        name=block.name,
                        arguments=block.input if isinstance(block.input, dict) else {},
                    ))

            return LLMResponse(
                content=content,
                tool_calls=tool_calls,
                model=response.model,
                tokens_used=(
                    response.usage.input_tokens + response.usage.output_tokens
                ),
                prompt_tokens=response.usage.input_tokens,
                completion_tokens=response.usage.output_tokens,
                latency_ms=latency_ms,
                finish_reason=response.stop_reason or "end_turn",
            )

        except Exception as e:
            logger.error(f"Anthropic tool generation failed: {e}")
            raise

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Stream a response from Claude."""
        system_message, converted_messages = self._convert_messages(messages)

        try:
            async with self.client.messages.stream(
                model=self.model,
                system=system_message,
                messages=converted_messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            ) as stream:
                async for text in stream.text_stream:
                    yield text

        except Exception as e:
            logger.error(f"Anthropic streaming failed: {e}")
            raise

    async def health_check(self) -> bool:
        """Check if Anthropic API is available."""
        if not self.api_key:
            logger.warning("Anthropic API key not configured")
            return False

        try:
            # Simple generation to verify API key
            await self.client.messages.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=10,
            )
            return True
        except Exception as e:
            logger.warning(f"Anthropic health check failed: {e}")
            return False
