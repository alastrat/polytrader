"""
Embedding providers for vector search.

Supports:
- OpenAI text-embedding-3-small (default)
- OpenAI text-embedding-ada-002 (legacy)
- Ollama nomic-embed-text (local via Ollama)
- Local sentence-transformers (offline)
"""

import logging
from typing import Optional
import numpy as np

from src.agent.providers.base import BaseEmbeddingProvider
from src.config import settings

logger = logging.getLogger(__name__)


# Add cosine_similarity as a helper function
def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    a = np.array(vec1)
    b = np.array(vec2)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """OpenAI embedding provider."""

    name = "openai"

    MODELS = {
        "text-embedding-3-small": 1536,
        "text-embedding-3-large": 3072,
        "text-embedding-ada-002": 1536,
    }

    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model
        self.dimensions = self.MODELS.get(model, 1536)
        self._client = None

    def cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        return cosine_similarity(vec1, vec2)

    async def health_check(self) -> bool:
        """Check if provider is available."""
        try:
            self._get_client()
            return True
        except Exception:
            return False

    def _get_client(self):
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=settings.openai_api_key)
            except ImportError:
                raise ImportError("openai package required for OpenAI embeddings")
        return self._client

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        client = self._get_client()

        response = await client.embeddings.create(
            model=self.model,
            input=text,
        )

        return response.data[0].embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        if not texts:
            return []

        client = self._get_client()

        # OpenAI supports batching up to 2048 inputs
        batch_size = 100
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            response = await client.embeddings.create(
                model=self.model,
                input=batch,
            )

            # Embeddings are returned in same order as input
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)

        return all_embeddings


class LocalEmbeddingProvider(BaseEmbeddingProvider):
    """
    Local embedding provider using sentence-transformers.

    Falls back to this when no API key is available.
    Runs entirely locally, no API calls needed.
    """

    name = "local"
    dimensions = 384  # all-MiniLM-L6-v2 default

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None

    def cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        return cosine_similarity(vec1, vec2)

    async def health_check(self) -> bool:
        """Check if provider is available."""
        try:
            self._get_model()
            return True
        except ImportError:
            return False

    def _get_model(self):
        """Lazy initialization of sentence-transformers model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name)
                self.dimension = self._model.get_sentence_embedding_dimension()
            except ImportError:
                raise ImportError(
                    "sentence-transformers package required for local embeddings. "
                    "Install with: pip install sentence-transformers"
                )
        return self._model

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        model = self._get_model()
        embedding = model.encode(text)
        return embedding.tolist()

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        if not texts:
            return []

        model = self._get_model()
        embeddings = model.encode(texts)
        return [e.tolist() for e in embeddings]


class MockEmbeddingProvider(BaseEmbeddingProvider):
    """
    Mock embedding provider for testing.

    Returns random vectors - useful for development without API keys.
    """

    name = "mock"
    dimensions = 384

    def cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        return cosine_similarity(vec1, vec2)

    async def health_check(self) -> bool:
        """Check if provider is available."""
        return True

    async def embed(self, text: str) -> list[float]:
        """Generate random embedding."""
        # Use text hash for reproducibility
        seed = hash(text) % (2**32)
        rng = np.random.RandomState(seed)
        vec = rng.randn(self.dimension)
        vec = vec / np.linalg.norm(vec)  # Normalize
        return vec.tolist()

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate random embeddings for batch."""
        return [await self.embed(text) for text in texts]


# Provider factory
_embedding_provider: Optional[BaseEmbeddingProvider] = None


def get_embedding_provider(
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> BaseEmbeddingProvider:
    """
    Get or create an embedding provider.

    Automatically selects provider based on available configuration:
    1. OpenAI if API key available
    2. Local sentence-transformers if installed
    3. Mock provider as fallback

    Args:
        provider: Provider name ('openai', 'local', 'mock')
        model: Model name for the provider

    Returns:
        Embedding provider instance
    """
    global _embedding_provider

    # Use cached provider if no specific one requested
    if _embedding_provider and not provider:
        return _embedding_provider

    # Explicit provider request
    if provider:
        if provider == "openai":
            return OpenAIEmbeddingProvider(model or "text-embedding-3-small")
        elif provider == "ollama":
            from src.agent.providers.ollama import OllamaEmbeddingProvider
            return OllamaEmbeddingProvider(model or "nomic-embed-text")
        elif provider == "local":
            return LocalEmbeddingProvider(model or "all-MiniLM-L6-v2")
        elif provider == "mock":
            return MockEmbeddingProvider()
        else:
            raise ValueError(f"Unknown embedding provider: {provider}")

    # Auto-detect best available provider
    if settings.openai_api_key:
        logger.info("Using OpenAI embedding provider")
        _embedding_provider = OpenAIEmbeddingProvider()
    else:
        try:
            # Try local provider
            provider = LocalEmbeddingProvider()
            provider._get_model()  # Test if it loads
            logger.info("Using local sentence-transformers embedding provider")
            _embedding_provider = provider
        except ImportError:
            logger.warning("Using mock embedding provider (no real embeddings)")
            _embedding_provider = MockEmbeddingProvider()

    return _embedding_provider


def embedding_to_bytes(embedding: list[float]) -> bytes:
    """Convert embedding to bytes for storage."""
    return np.array(embedding, dtype=np.float32).tobytes()


def bytes_to_embedding(data: bytes) -> list[float]:
    """Convert bytes back to embedding list."""
    return np.frombuffer(data, dtype=np.float32).tolist()
