from openai import AsyncOpenAI

from app.services.ai.providers.base import BaseAIProvider


class OpenAICompatibleProvider(BaseAIProvider):
    def __init__(self, api_key: str, base_url: str, model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url.rstrip("/"))
        self.model = model

    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content or ""

    async def list_models(self) -> list[str]:
        return [self.model, "gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]
