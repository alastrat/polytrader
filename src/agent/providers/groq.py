"""
Groq LLM Provider.

Uses Groq's OpenAI-compatible API for ultra-fast LLM inference.

Features:
- OpenAI-compatible API
- Tool calling support
- Streaming responses
- Extremely fast inference

Requires: GROQ_API_KEY environment variable
"""

import json
import logging
import os
import time
from typing import AsyncIterator, Optional

from openai import AsyncOpenAI

from src.agent.providers.base import (
    BaseLLMProvider,
    LLMResponse,
    ToolCall,
)

logger = logging.getLogger(__name__)


class GroqProvider(BaseLLMProvider):
    """
    Groq provider for ultra-fast LLM inference.
    """

    name = "groq"
    supports_tools = True
    supports_streaming = True
    supports_vision = False

    MODELS = {
        "llama-3.3-70b-versatile": 128000,
        "llama-3.1-70b-versatile": 128000,
        "llama-3.1-8b-instant": 128000,
        "mixtral-8x7b-32768": 32768,
        "gemma2-9b-it": 8192,
    }

    def __init__(
        self,
        model: str = "llama-3.3-70b-versatile",
        api_key: Optional[str] = None,
    ):
        self.model = model
        # Try settings first, then env var
        if api_key:
            self.api_key = api_key
        else:
            try:
                from src.config import settings
                self.api_key = settings.groq_api_key
            except Exception:
                self.api_key = os.getenv("GROQ_API_KEY")

        self.context_limit = self.MODELS.get(model, 128000)
        self._client = None

        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY not found. Set the GROQ_API_KEY environment variable."
            )

    @property
    def client(self) -> AsyncOpenAI:
        """Lazy load OpenAI client configured for Groq."""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://api.groq.com/openai/v1",
            )
        return self._client

    async def generate(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using Groq."""
        start_time = time.time()

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )

            latency_ms = (time.time() - start_time) * 1000

            choice = response.choices[0]
            content = choice.message.content or ""

            return LLMResponse(
                content=content,
                tool_calls=[],
                model=self.model,
                tokens_used=response.usage.total_tokens if response.usage else 0,
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0,
                latency_ms=latency_ms,
                finish_reason=choice.finish_reason or "stop",
            )

        except Exception as e:
            logger.error(f"Groq generation failed: {e}")
            raise

    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """Generate with tool/function calling."""
        start_time = time.time()

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools if tools else None,
                tool_choice=tool_choice if tools else None,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )

            latency_ms = (time.time() - start_time) * 1000

            choice = response.choices[0]
            content = choice.message.content or ""

            # Parse tool calls
            tool_calls = []
            if choice.message.tool_calls:
                for tc in choice.message.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        args = {"raw": tc.function.arguments}

                    tool_calls.append(ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=args,
                    ))

            return LLMResponse(
                content=content,
                tool_calls=tool_calls,
                model=self.model,
                tokens_used=response.usage.total_tokens if response.usage else 0,
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0,
                latency_ms=latency_ms,
                finish_reason=choice.finish_reason or "stop",
            )

        except Exception as e:
            logger.error(f"Groq tool generation failed: {e}")
            raise

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Stream a response from Groq."""
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"Groq streaming failed: {e}")
            raise

    async def health_check(self) -> bool:
        """Check if Groq API is available."""
        try:
            # Simple test request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=5,
            )
            return True
        except Exception as e:
            logger.warning(f"Groq health check failed: {e}")
            return False

    async def close(self):
        """Close the client."""
        if self._client:
            await self._client.close()
            self._client = None
