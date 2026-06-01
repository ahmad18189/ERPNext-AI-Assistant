from abc import ABC, abstractmethod
from typing import AsyncIterator


class BaseAIProvider(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        pass

    @abstractmethod
    async def list_models(self) -> list[str]:
        pass
