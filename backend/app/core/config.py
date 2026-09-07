import os
import warnings
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Document RAG Assistant"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "smart-rag-super-secret-key-change-in-production-2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 3  # 3 days
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = DATA_DIR / "uploads"
    VECTORSTORE_DIR: Path = DATA_DIR / "vectorstore"
    DATABASE_URL: str = f"sqlite:///{DATA_DIR}/app.db"
    
    # Vector DB
    VECTORSTORE_TYPE: str = "faiss"  # "chroma" or "faiss"
    
    # Embeddings
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_PROVIDER: str = "huggingface"  # "huggingface" or "openai"
    
    # LLM Settings
    LLM_PROVIDER: str = "gemini"  # "gemini", "openai", "ollama"
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = "gemini-3.6-flash"
    
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = "gpt-4o-mini"
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"
    
    # Processing Defaults
    MAX_FILE_SIZE_MB: int = 25
    DEFAULT_CHUNK_SIZE: int = 1000
    DEFAULT_CHUNK_OVERLAP: int = 150
    MAX_RETRIES: int = 0

    class Config:
        env_file = [str(Path(__file__).resolve().parent.parent.parent / ".env"), ".env"]
        extra = "ignore"

settings = Settings()

# Warn if running with the default insecure secret key
if settings.SECRET_KEY == "smart-rag-super-secret-key-change-in-production-2026":
    warnings.warn(
        "[WARN] Using the default insecure SECRET_KEY. Set a strong SECRET_KEY in backend/.env for production.",
        UserWarning,
        stacklevel=1
    )

# Ensure directories exist
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
