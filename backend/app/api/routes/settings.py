from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.settings import AppSettingsResponse, AppSettingsUpdate, ProviderInfo
from app.services.ai.factory import PROVIDERS, get_provider
from app.services.settings_service import get_settings_response, update_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=AppSettingsResponse)
def get_settings(db: Session = Depends(get_db)):
    return get_settings_response(db)


@router.patch("", response_model=AppSettingsResponse)
def patch_settings(body: AppSettingsUpdate, db: Session = Depends(get_db)):
    return update_settings(db, body)
