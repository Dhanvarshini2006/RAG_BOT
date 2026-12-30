from pydantic import BaseModel
from typing import Optional


class SystemSettings(BaseModel):
    llm_provider: str = "gemini"
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_model: str = "gpt-4o-mini"
    ollama_model: str = "llama3"
    ollama_base_url: str = "http://localhost:11434"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    vectorstore_type: str = "faiss"


class SystemSettingsUpdate(BaseModel):
    llm_provider: Optional[str] = None
    gemini_model: Optional[str] = None
    openai_model: Optional[str] = None
    ollama_model: Optional[str] = None
    ollama_base_url: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None
    vectorstore_type: Optional[str] = None
