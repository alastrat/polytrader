"""
Base class for LLM providers.

Supports multiple providers with a common interface:
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude 3)
- Ollama (local models)

Each provider implements the same interface for:
- Text generation
- Tool/function calling
- Streaming responses
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Optional


@dataclass
class ToolCall:
    """Represents a tool call from the LLM."""

    id: str
    name: str
    arguments: dict[str, Any]

    def dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "arguments": self.arguments,
        }


@dataclass
class LLMResponse:
    """Response from an LLM provider."""

    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    model: str = ""
    tokens_used: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0
    finish_reason: str = "stop"

    @property
    def has_tool_calls(self) -> bool:
        return len(self.tool_calls) > 0


class BaseLLMProvider(ABC):
    """
    Abstract base class for LLM providers.

    All providers must implement:
    - generate(): Basic text generation
    - generate_with_tools(): Generation with tool/function calling
    - health_check(): Verify provider is available

    Optional:
    - stream(): Streaming generation
    - embed(): Text embedding
    """

    name: str = "base"
    context_limit: int = 8192
    supports_tools: bool = True
    supports_streaming: bool = True
    supports_vision: bool = False

    @abstractmethod
    async def generate(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """
        Generate a response from the LLM.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """
        Generate a response with tool/function calling support.

        Args:
            messages: List of message dicts
            tools: List of tool definitions (OpenAI format)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            tool_choice: "auto", "none", or specific tool name

        Returns:
            LLMResponse with content and/or tool calls
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the provider is available and working.

        Returns:
            True if provider is healthy
        """
        pass

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """
        Stream a response from the LLM.

        Default implementation falls back to non-streaming.
        Override for true streaming support.
        """
        response = await self.generate(messages, temperature, max_tokens)
        yield response.content

    async def embed(self, text: str) -> list[float]:
        """
        Generate embeddings for text.

        Not all providers support this.
        """
        raise NotImplementedError(
            f"{self.name} provider does not support embeddings"
        )


class BaseEmbeddingProvider(ABC):
    """Base class for embedding providers."""

    name: str = "base"
    dimensions: int = 1536

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Generate embeddings for a single text."""
        pass

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if provider is available."""
        pass
