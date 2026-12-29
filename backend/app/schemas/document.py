from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    chunk_count: int
    status: str
    summary: Optional[str] = None
    keywords: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentSummaryResponse(BaseModel):
    document_id: int
    filename: str
    summary: str
    keywords: List[str]
