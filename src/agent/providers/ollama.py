"""
Ollama LLM Provider - Local model support.

Supports running LLMs locally via Ollama:
- Llama 3 (8B, 70B)
- Mixtral (8x7B)
- Phi-3
- CodeLlama
- Mistral
- And many more from https://ollama.ai/library

Features:
- No API key required (runs locally)
- OpenAI-compatible API
- Tool calling (for supported models)
- Streaming responses

Requires Ollama to be installed and running:
    curl -fsSL https://ollama.com/install.sh | sh
    ollama serve
    ollama pull llama3
"""

import json
import logging
import os
import time
from typing import AsyncIterator, Optional

import httpx

from src.agent.providers.base import (
    BaseLLMProvider,
    BaseEmbeddingProvider,
    LLMResponse,
    ToolCall,
)

logger = logging.getLogger(__name__)


class OllamaProvider(BaseLLMProvider):
    """
    Ollama provider for local LLM inference.

    Ollama provides an OpenAI-compatible API, making it easy to swap
    between local and cloud models.
    """

    name = "ollama"
    supports_tools = True  # Llama 3+ supports tools
    supports_streaming = True
    supports_vision = False  # LLaVA models support vision, but not implemented yet

    # Context windows vary by model
    MODELS = {
        "llama3": 8192,
        "llama3:8b": 8192,
        "llama3:70b": 8192,
        "llama3.1": 128000,
        "llama3.1:8b": 128000,
        "llama3.1:70b": 128000,
        "llama3.2": 128000,
        "mixtral": 32768,
        "mixtral:8x7b": 32768,
        "mistral": 8192,
        "phi3": 4096,
        "phi3:medium": 4096,
        "codellama": 16384,
        "codellama:34b": 16384,
        "qwen2": 32768,
        "gemma2": 8192,
    }

    def __init__(
        self,
        model: str = "llama3",
        base_url: Optional[str] = None,
    ):
        self.model = model
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.context_limit = self.MODELS.get(model, 8192)
        self._client = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy load HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=120.0,  # Longer timeout for local inference
            )
        return self._client

    async def generate(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using Ollama."""
        start_time = time.time()

        try:
            # Ollama uses the /api/chat endpoint for chat models
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                },
            }

            if max_tokens:
                payload["options"]["num_predict"] = max_tokens

            response = await self.client.post("/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.time() - start_time) * 1000

            # Parse response
            message = data.get("message", {})
            content = message.get("content", "")

            # Ollama provides token counts in eval_count and prompt_eval_count
            prompt_tokens = data.get("prompt_eval_count", 0)
            completion_tokens = data.get("eval_count", 0)

            return LLMResponse(
                content=content,
                tool_calls=[],
                model=self.model,
                tokens_used=prompt_tokens + completion_tokens,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency_ms,
                finish_reason="stop",
            )

        except httpx.ConnectError:
            logger.error(
                f"Failed to connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: ollama serve"
            )
            raise
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            raise

    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """
        Generate with tool/function calling.

        Note: Tool calling support varies by model. Llama 3+ models
        have native tool calling support.
        """
        start_time = time.time()

        try:
            # Convert OpenAI tool format to Ollama format
            ollama_tools = []
            for tool in tools:
                if tool.get("type") == "function":
                    func = tool.get("function", {})
                    ollama_tools.append({
                        "type": "function",
                        "function": {
                            "name": func.get("name"),
                            "description": func.get("description"),
                            "parameters": func.get("parameters", {}),
                        }
                    })

            payload = {
                "model": self.model,
                "messages": messages,
                "tools": ollama_tools,
                "stream": False,
                "options": {
                    "temperature": temperature,
                },
            }

            if max_tokens:
                payload["options"]["num_predict"] = max_tokens

            response = await self.client.post("/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.time() - start_time) * 1000

            # Parse response
            message = data.get("message", {})
            content = message.get("content", "")

            # Parse tool calls from Ollama response
            tool_calls = []
            raw_tool_calls = message.get("tool_calls", [])

            for i, tc in enumerate(raw_tool_calls):
                func = tc.get("function", {})

                # Parse arguments
                args = func.get("arguments", {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {"raw": args}

                tool_calls.append(ToolCall(
                    id=f"call_{i}_{int(time.time())}",
                    name=func.get("name", "unknown"),
                    arguments=args,
                ))

            # Token counts
            prompt_tokens = data.get("prompt_eval_count", 0)
            completion_tokens = data.get("eval_count", 0)

            return LLMResponse(
                content=content,
                tool_calls=tool_calls,
                model=self.model,
                tokens_used=prompt_tokens + completion_tokens,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency_ms,
                finish_reason="tool_calls" if tool_calls else "stop",
            )

        except httpx.ConnectError:
            logger.error(
                f"Failed to connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: ollama serve"
            )
            raise
        except Exception as e:
            logger.error(f"Ollama tool generation failed: {e}")
            raise

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Stream a response from Ollama."""
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": True,
                "options": {
                    "temperature": temperature,
                },
            }

            if max_tokens:
                payload["options"]["num_predict"] = max_tokens

            async with self.client.stream("POST", "/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            message = data.get("message", {})
                            content = message.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

        except httpx.ConnectError:
            logger.error(
                f"Failed to connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: ollama serve"
            )
            raise
        except Exception as e:
            logger.error(f"Ollama streaming failed: {e}")
            raise

    async def health_check(self) -> bool:
        """Check if Ollama is available and the model is pulled."""
        try:
            # Check if Ollama is running
            response = await self.client.get("/api/tags")
            if response.status_code != 200:
                return False

            # Check if the requested model is available
            data = response.json()
            models = data.get("models", [])
            model_names = [m.get("name", "").split(":")[0] for m in models]

            # Also check full names with tags
            full_names = [m.get("name", "") for m in models]

            model_base = self.model.split(":")[0]

            if model_base in model_names or self.model in full_names:
                return True

            logger.warning(
                f"Model {self.model} not found in Ollama. "
                f"Available models: {full_names}. "
                f"Pull with: ollama pull {self.model}"
            )
            return False

        except httpx.ConnectError:
            logger.warning(
                f"Ollama not running at {self.base_url}. "
                "Start with: ollama serve"
            )
            return False
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    async def list_models(self) -> list[str]:
        """List available models in Ollama."""
        try:
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return [m.get("name", "") for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"Failed to list Ollama models: {e}")
            return []

    async def pull_model(self, model: str) -> bool:
        """
        Pull a model from Ollama registry.

        Note: This can take a while for large models.
        """
        try:
            payload = {"name": model}
            response = await self.client.post("/api/pull", json=payload, timeout=600.0)
            response.raise_for_status()
            logger.info(f"Successfully pulled model: {model}")
            return True
        except Exception as e:
            logger.error(f"Failed to pull model {model}: {e}")
            return False

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """
    Ollama embedding provider for local embeddings.

    Uses models like nomic-embed-text, all-minilm, etc.
    """

    name = "ollama"
    dimensions = 768  # Default for nomic-embed-text

    MODELS = {
        "nomic-embed-text": 768,
        "all-minilm": 384,
        "mxbai-embed-large": 1024,
    }

    def __init__(
        self,
        model: str = "nomic-embed-text",
        base_url: Optional[str] = None,
    ):
        self.model = model
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.dimensions = self.MODELS.get(model, 768)
        self._client = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy load HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=60.0,
            )
        return self._client

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        try:
            payload = {
                "model": self.model,
                "prompt": text,
            }

            response = await self.client.post("/api/embeddings", json=payload)
            response.raise_for_status()
            data = response.json()

            return data.get("embedding", [])

        except httpx.ConnectError:
            logger.error(
                f"Failed to connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: ollama serve"
            )
            raise
        except Exception as e:
            logger.error(f"Ollama embedding failed: {e}")
            raise

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        # Ollama doesn't have native batch embedding, so we do it sequentially
        embeddings = []
        for text in texts:
            embedding = await self.embed(text)
            embeddings.append(embedding)
        return embeddings

    async def health_check(self) -> bool:
        """Check if Ollama embeddings are available."""
        try:
            await self.embed("test")
            return True
        except Exception:
            return False

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
