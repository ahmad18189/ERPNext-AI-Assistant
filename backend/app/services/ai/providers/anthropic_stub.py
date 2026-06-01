from app.services.ai.providers.base import BaseAIProvider


class AnthropicProvider(BaseAIProvider):
    """Placeholder for future Anthropic support."""

    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        raise NotImplementedError("Anthropic provider is not yet implemented.")

    async def list_models(self) -> list[str]:
        return ["claude-3-5-sonnet-20241022"]
