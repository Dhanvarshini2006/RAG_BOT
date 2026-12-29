from pydantic import BaseModel, ConfigDict
from typing import List, Dict, Any
from datetime import datetime

class DashboardStats(BaseModel):
    total_users: int
    total_documents: int
    total_chats: int
    total_queries: int
    total_storage_mb: float
    avg_response_time_ms: float
    files_by_type: Dict[str, int]
    recent_queries: List[str]

class SystemLogResponse(BaseModel):
    id: int
    level: str
    module: str
    message: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
