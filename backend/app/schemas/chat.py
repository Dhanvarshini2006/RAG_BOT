from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class SourceCitation(BaseModel):
    document_id: int
    document_name: str
    page_number: Optional[int] = 1
    chunk_index: int
    similarity_score: float
    content: str

class ChatMessageCreate(BaseModel):
    session_id: Optional[int] = None
    message: str
    document_ids: Optional[List[int]] = None
    llm_provider: Optional[str] = None # "gemini", "openai", "ollama"

class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    citations: List[SourceCitation] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SessionResponse(BaseModel):
    id: int
    title: str
    is_favorite: str
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)

class SessionUpdate(BaseModel):
    title: Optional[str] = None
    is_favorite: Optional[str] = None
