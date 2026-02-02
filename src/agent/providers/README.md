# LLM Providers

Provider abstraction layer for multi-model LLM support in PolyTrader agents.

## Supported Providers

### OpenAI
- Models: `gpt-4-turbo`, `gpt-4`, `gpt-3.5-turbo`
- Features: Tool calling, vision, streaming
- Requires: `OPENAI_API_KEY` environment variable

### Anthropic
- Models: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`, `claude-3-haiku-20240307`, `claude-3-5-sonnet-20241022`
- Features: Tool calling, vision, streaming
- Requires: `ANTHROPIC_API_KEY` environment variable

### Ollama (Local)
- Models: `llama3`, `llama3.1`, `mixtral`, `mistral`, `phi3`, `codellama`, `qwen2`, `gemma2`
- Features: Tool calling (Llama 3+), streaming
- Requires: Ollama running locally (no API key needed)

## Quick Start

```python
from src.agent.providers import get_provider

# Get a provider instance
provider = get_provider("openai", "gpt-4-turbo")

# Generate a response
response = await provider.generate([
    {"role": "user", "content": "Hello!"}
])
print(response.content)

# Generate with tools
response = await provider.generate_with_tools(
    messages=[{"role": "user", "content": "What's the weather?"}],
    tools=[{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather for a location",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"}
                }
            }
        }
    }]
)

if response.tool_calls:
    for tc in response.tool_calls:
        print(f"Tool: {tc.name}, Args: {tc.arguments}")
```

## Ollama Setup

1. Install Ollama:
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. Start the Ollama server:
   ```bash
   ollama serve
   ```

3. Pull a model:
   ```bash
   ollama pull llama3
   ```

4. Use in code:
   ```python
   from src.agent.providers import get_provider

   provider = get_provider("ollama", "llama3")

   # Check if available
   if await provider.health_check():
       response = await provider.generate([
           {"role": "user", "content": "Hello!"}
       ])
   ```

## Provider Fallback Chain

The agent runner automatically falls back through providers if one is unavailable:

1. Configured provider (e.g., `anthropic/claude-3-5-sonnet`)
2. OpenAI GPT-4 Turbo
3. OpenAI GPT-3.5 Turbo
4. Anthropic Claude 3.5 Sonnet
5. Ollama Llama 3 (local, no API key needed)

```python
from src.agent.providers import get_best_available_provider

# Get the best available provider
provider_name, provider = await get_best_available_provider()
print(f"Using: {provider_name}")
```

## Provider Caching

Provider instances are cached by default for performance:

```python
# These return the same cached instance
provider1 = get_provider("openai", "gpt-4-turbo")
provider2 = get_provider("openai", "gpt-4-turbo")
assert provider1 is provider2

# Get a fresh instance
provider3 = get_provider("openai", "gpt-4-turbo", use_cache=False)

# Clear the cache
from src.agent.providers import clear_provider_cache
clear_provider_cache()
```

## Embedding Providers

For vector search and semantic similarity:

```python
from src.agent.providers import get_embedding_provider

# Auto-detect best available
provider = get_embedding_provider()

# Or specify explicitly
provider = get_embedding_provider("openai", "text-embedding-3-small")
provider = get_embedding_provider("ollama", "nomic-embed-text")
provider = get_embedding_provider("local")  # sentence-transformers

# Generate embeddings
embedding = await provider.embed("Some text to embed")
embeddings = await provider.embed_batch(["text1", "text2", "text3"])
```

## Environment Variables

```bash
# LLM Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://localhost:11434  # Default

# Defaults
DEFAULT_LLM_PROVIDER=openai
DEFAULT_LLM_MODEL=gpt-4-turbo
```

## Adding a New Provider

1. Create a new file `src/agent/providers/newprovider.py`
2. Implement `BaseLLMProvider` interface
3. Register in `factory.py` PROVIDERS dict
4. Add to `get_provider()` function
5. Export in `__init__.py`

Example:
```python
from src.agent.providers.base import BaseLLMProvider, LLMResponse

class NewProvider(BaseLLMProvider):
    name = "newprovider"
    supports_tools = True
    supports_streaming = True
    supports_vision = False

    def __init__(self, model: str = "default-model"):
        self.model = model
        self.context_limit = 8192

    async def generate(self, messages, temperature=0.7, max_tokens=None):
        # Implementation
        pass

    async def generate_with_tools(self, messages, tools, **kwargs):
        # Implementation
        pass

    async def health_check(self) -> bool:
        # Return True if provider is available
        pass
```
