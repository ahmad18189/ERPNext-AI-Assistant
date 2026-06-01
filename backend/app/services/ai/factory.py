from app.config import get_settings
from app.schemas.settings import AISettings
from app.services.ai.providers.anthropic_stub import AnthropicProvider
from app.services.ai.providers.base import BaseAIProvider
from app.services.ai.providers.ollama import OllamaProvider
from app.services.ai.providers.openai_compat import OpenAICompatibleProvider

PROVIDERS = {
    "ollama": {"name": "Ollama", "models": ["llama3.2", "mistral", "phi3"]},
    "openai": {"name": "OpenAI", "models": ["gpt-4o-mini", "gpt-4o"]},
    "openrouter": {
        "name": "OpenRouter",
        "models": ["openai/gpt-4o-mini", "anthropic/claude-3.5-sonnet"],
    },
    "anthropic": {"name": "Anthropic (future)", "models": []},
}


def get_provider(ai: AISettings) -> BaseAIProvider:
    settings = get_settings()
    if ai.provider == "ollama":
        return OllamaProvider(base_url=ai.ollama_base_url or settings.ollama_base_url, model=ai.model)
    if ai.provider == "openrouter":
        key = ai.openai_api_key or settings.openai_api_key
        base = ai.openai_base_url or "https://openrouter.ai/api/v1"
        return OpenAICompatibleProvider(api_key=key, base_url=base, model=ai.model)
    if ai.provider == "openai":
        key = ai.openai_api_key or settings.openai_api_key
        base = ai.openai_base_url or settings.openai_base_url
        return OpenAICompatibleProvider(api_key=key, base_url=base, model=ai.model)
    if ai.provider == "anthropic":
        return AnthropicProvider()
    raise ValueError(f"Unknown provider: {ai.provider}")
