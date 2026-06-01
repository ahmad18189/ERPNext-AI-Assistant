from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.settings import ProviderInfo, ProviderTestRequest
from app.services.ai.factory import PROVIDERS, get_provider
from app.services.ai.providers.ollama import OllamaProvider
from app.services.settings_service import get_settings_response

router = APIRouter(prefix="/api/providers", tags=["providers"])


@router.get("", response_model=list[ProviderInfo])
async def list_providers():
    providers = []
    for provider_id, provider in PROVIDERS.items():
        models = provider.get("models", [])
        if provider_id == "ollama":
            models = await OllamaProvider().list_models()
        providers.append(ProviderInfo(id=provider_id, name=provider["name"], models=models))
    return providers


@router.post("/test")
async def test_provider(body: ProviderTestRequest | None = None, db: Session = Depends(get_db)):
    settings = get_settings_response(db)
    ai_settings = body.ai if body else settings.ai
    try:
        provider = get_provider(ai_settings)
        models = await provider.list_models()
        reply = await provider.chat(
            [{"role": "user", "content": "Reply with OK only."}],
            temperature=0,
            max_tokens=10,
        )
        return {"success": True, "models": models, "reply": reply[:100]}
    except Exception as e:
        raise HTTPException(400, str(e)) from e
