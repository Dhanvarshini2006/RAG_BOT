from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user, get_admin_user
from app.models.user import User
from app.models.system_config import SystemConfig
from app.schemas.settings import SystemSettings, SystemSettingsUpdate
from app.core.config import settings as app_settings

router = APIRouter(prefix="/settings", tags=["Settings"])


def _get_defaults() -> dict:
    return {
        "llm_provider": app_settings.LLM_PROVIDER,
        "gemini_model": app_settings.GEMINI_MODEL,
        "openai_model": app_settings.OPENAI_MODEL,
        "ollama_model": app_settings.OLLAMA_MODEL,
        "ollama_base_url": app_settings.OLLAMA_BASE_URL,
        "chunk_size": str(app_settings.DEFAULT_CHUNK_SIZE),
        "chunk_overlap": str(app_settings.DEFAULT_CHUNK_OVERLAP),
        "vectorstore_type": app_settings.VECTORSTORE_TYPE,
    }


def _apply_to_runtime(updates: dict):
    if "llm_provider" in updates:
        app_settings.LLM_PROVIDER = str(updates["llm_provider"])
    if "gemini_model" in updates:
        app_settings.GEMINI_MODEL = str(updates["gemini_model"])
    if "openai_model" in updates:
        app_settings.OPENAI_MODEL = str(updates["openai_model"])
    if "ollama_model" in updates:
        app_settings.OLLAMA_MODEL = str(updates["ollama_model"])
    if "ollama_base_url" in updates:
        app_settings.OLLAMA_BASE_URL = str(updates["ollama_base_url"])
    if "chunk_size" in updates:
        app_settings.DEFAULT_CHUNK_SIZE = int(updates["chunk_size"])
    if "chunk_overlap" in updates:
        app_settings.DEFAULT_CHUNK_OVERLAP = int(updates["chunk_overlap"])
    if "vectorstore_type" in updates:
        app_settings.VECTORSTORE_TYPE = str(updates["vectorstore_type"])


def apply_persisted_settings(db: Session):
    """Hydrate runtime settings from persisted SystemConfig rows on startup."""
    rows = db.query(SystemConfig).all()
    if rows:
        _apply_to_runtime({row.key: row.value for row in rows})


def _get_config_map(db: Session) -> dict:
    """Load all system config values from DB, falling back to runtime defaults."""
    defaults = _get_defaults()
    rows = db.query(SystemConfig).all()
    db_map = {row.key: row.value for row in rows}
    return {key: db_map.get(key, default) for key, default in defaults.items()}


@router.get("", response_model=SystemSettings)
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
        vectorstore_type=cfg["vectorstore_type"],
    )


@router.post("", response_model=SystemSettings)
def update_settings(
    settings_in: SystemSettingsUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """Saves updated system configuration values to the database (Admin only)."""
    updates = settings_in.model_dump(exclude_none=True)
    valid_keys = _get_defaults().keys()

    for key, value in updates.items():
        if key not in valid_keys:
            continue
        existing = db.query(SystemConfig).filter(SystemConfig.key == key).first()
        if existing:
            existing.value = str(value)
        else:
            db.add(SystemConfig(key=key, value=str(value)))

    db.commit()
    _apply_to_runtime(updates)

    if "vectorstore_type" in updates:
        from app.services.vectorstore_service import vectorstore_service
        try:
            vectorstore_service.switch_store(str(updates["vectorstore_type"]), db=db)
        except Exception as e:
            print(f"VectorStore switch warning: {e}")

    return get_settings(db, admin)
