from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.system_config import SystemConfig
from app.schemas.settings import SystemSettings, SystemSettingsUpdate
from app.core.config import settings as app_settings

router = APIRouter(prefix="/settings", tags=["Settings"])

# These are the valid configurable keys and their defaults from .env
_DEFAULTS = {
    "llm_provider": app_settings.LLM_PROVIDER,
    "gemini_model": app_settings.GEMINI_MODEL,
    "openai_model": app_settings.OPENAI_MODEL,
    "ollama_model": app_settings.OLLAMA_MODEL,
    "ollama_base_url": app_settings.OLLAMA_BASE_URL,
    "chunk_size": str(app_settings.DEFAULT_CHUNK_SIZE),
    "chunk_overlap": str(app_settings.DEFAULT_CHUNK_OVERLAP),
}


def _get_config_map(db: Session) -> dict:
    """Load all system config values from DB, falling back to .env defaults."""
    rows = db.query(SystemConfig).all()
    db_map = {row.key: row.value for row in rows}
    result = {}
    for key, default in _DEFAULTS.items():
        result[key] = db_map.get(key, default)
    return result


@router.get("", response_model=SystemSettings)
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns the current system configuration (non-secret keys only)."""
    cfg = _get_config_map(db)
    return SystemSettings(
        llm_provider=cfg["llm_provider"],
        gemini_model=cfg["gemini_model"],
        openai_model=cfg["openai_model"],
        ollama_model=cfg["ollama_model"],
        ollama_base_url=cfg["ollama_base_url"],
        chunk_size=int(cfg["chunk_size"]),
        chunk_overlap=int(cfg["chunk_overlap"]),
    )


@router.post("", response_model=SystemSettings)
def update_settings(
    settings_in: SystemSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Saves updated system configuration values to the database."""
    updates = settings_in.model_dump(exclude_none=True)

    for key, value in updates.items():
        if key not in _DEFAULTS:
            continue
        existing = db.query(SystemConfig).filter(SystemConfig.key == key).first()
        if existing:
            existing.value = str(value)
        else:
            db.add(SystemConfig(key=key, value=str(value)))

    db.commit()

    # Apply runtime changes to the global settings object for the current process
    if "llm_provider" in updates:
        app_settings.LLM_PROVIDER = updates["llm_provider"]
    if "gemini_model" in updates:
        app_settings.GEMINI_MODEL = updates["gemini_model"]
    if "openai_model" in updates:
        app_settings.OPENAI_MODEL = updates["openai_model"]
    if "chunk_size" in updates:
        app_settings.DEFAULT_CHUNK_SIZE = int(updates["chunk_size"])
    if "chunk_overlap" in updates:
        app_settings.DEFAULT_CHUNK_OVERLAP = int(updates["chunk_overlap"])

    return get_settings(db, current_user)
