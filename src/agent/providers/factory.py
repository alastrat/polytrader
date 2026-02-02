"""
Provider factory for creating LLM and embedding providers.

Supports:
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude 3)
- Ollama (local models via Ollama server)

Features:
- Provider instance caching for performance
- Automatic fallback to available providers
- Health checks before returning providers

Usage:
    provider = get_provider("openai", "gpt-4-turbo")
    response = await provider.generate(messages)
"""

import logging
import os
from typing import Optional

from src.agent.providers.base import BaseLLMProvider, BaseEmbeddingProvider

logger = logging.getLogger(__name__)

# Provider instance cache for performance
# Key: (provider_name, model) -> provider instance
_provider_cache: dict[tuple[str, str], BaseLLMProvider] = {}

# Registry of available providers
PROVIDERS = {
    "openai": {
        "models": ["gpt-4-turbo", "gpt-4", "gpt-3.5-turbo"],
        "default": "gpt-4-turbo",
        "supports_tools": True,
        "supports_vision": True,
    },
    "anthropic": {
        "models": [
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
            "claude-3-5-sonnet-20241022",
        ],
        "default": "claude-3-5-sonnet-20241022",
        "supports_tools": True,
        "supports_vision": True,
    },
    "groq": {
        "models": [
            "llama-3.3-70b-versatile",
            "llama-3.1-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ],
        "default": "llama-3.3-70b-versatile",
        "supports_tools": True,
        "supports_vision": False,
    },
    "ollama": {
        "models": [
            "llama3", "llama3:8b", "llama3:70b",
            "llama3.1", "llama3.1:8b", "llama3.1:70b",
            "llama3.2", "mixtral", "mistral",
            "phi3", "codellama", "qwen2", "gemma2"
        ],
        "default": "llama3",
        "supports_tools": True,  # Llama 3+ supports tools
        "supports_vision": False,
    },
}


def get_provider(
    provider: str,
    model: Optional[str] = None,
    use_cache: bool = True,
) -> BaseLLMProvider:
    """
    Get an LLM provider instance.

    Provider instances are cached by default for performance.
    Use use_cache=False to get a fresh instance.

    Args:
        provider: Provider name ("openai", "anthropic", "ollama")
        model: Optional model name (uses default if not specified)
        use_cache: Whether to use cached instance (default True)

    Returns:
        Configured provider instance

    Raises:
        ValueError: If provider is unknown
    """
    provider = provider.lower()

    if provider not in PROVIDERS:
        raise ValueError(
            f"Unknown provider: {provider}. "
            f"Available: {list(PROVIDERS.keys())}"
        )

    # Use default model if not specified
    if not model:
        model = PROVIDERS[provider]["default"]

    # Check cache first
    cache_key = (provider, model)
    if use_cache and cache_key in _provider_cache:
        logger.debug(f"Using cached provider: {provider}/{model}")
        return _provider_cache[cache_key]

    # Create provider instance
    if provider == "openai":
        from src.agent.providers.openai import OpenAIProvider
        instance = OpenAIProvider(model=model)

    elif provider == "anthropic":
        from src.agent.providers.anthropic import AnthropicProvider
        instance = AnthropicProvider(model=model)

    elif provider == "groq":
        from src.agent.providers.groq import GroqProvider
        instance = GroqProvider(model=model)

    elif provider == "ollama":
        from src.agent.providers.ollama import OllamaProvider
        instance = OllamaProvider(model=model)

    else:
        raise ValueError(f"Unknown provider: {provider}")

    # Cache the instance
    if use_cache:
        _provider_cache[cache_key] = instance
        logger.debug(f"Cached new provider: {provider}/{model}")

    return instance


def clear_provider_cache() -> None:
    """Clear the provider cache. Useful for testing or reconfiguration."""
    global _provider_cache
    _provider_cache.clear()
    logger.info("Provider cache cleared")


def get_embedding_provider(
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> BaseEmbeddingProvider:
    """
    Get an embedding provider instance.

    If no provider specified, auto-detects based on available configuration.

    Args:
        provider: Provider name ('openai', 'local', 'mock')
        model: Optional model name

    Returns:
        Configured embedding provider instance
    """
    # Use the smart auto-detection from embeddings module
    from src.agent.providers.embeddings import get_embedding_provider as _get_provider
    return _get_provider(provider, model)


async def get_best_available_provider(
    preferred_order: Optional[list[str]] = None
) -> tuple[str, BaseLLMProvider]:
    """
    Get the best available provider based on configured API keys.

    Checks providers in order and returns the first one that passes
    health check.

    Args:
        preferred_order: Optional list of provider names to try in order

    Returns:
        Tuple of (provider_name, provider_instance)

    Raises:
        RuntimeError: If no providers are available
    """
    if preferred_order is None:
        preferred_order = ["openai", "anthropic", "ollama"]

    for provider_name in preferred_order:
        try:
            provider = get_provider(provider_name)

            if await provider.health_check():
                logger.info(f"Using {provider_name} provider")
                return provider_name, provider

        except (ValueError, NotImplementedError):
            continue
        except Exception as e:
            logger.warning(f"Failed to initialize {provider_name}: {e}")
            continue

    raise RuntimeError(
        "No LLM providers available. "
        "Please configure OPENAI_API_KEY or ANTHROPIC_API_KEY."
    )


def list_available_providers() -> dict[str, dict]:
    """List all registered providers and their capabilities."""
    available = {}

    for name, config in PROVIDERS.items():
        # Check if API key is configured
        if name == "openai":
            has_key = bool(os.getenv("OPENAI_API_KEY"))
        elif name == "anthropic":
            has_key = bool(os.getenv("ANTHROPIC_API_KEY"))
        elif name == "groq":
            has_key = bool(os.getenv("GROQ_API_KEY"))
        elif name == "ollama":
            has_key = True  # Local, no key needed
        else:
            has_key = False

        available[name] = {
            **config,
            "configured": has_key,
        }

    return available
