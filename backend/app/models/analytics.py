from sqlalchemy import Column, Integer, String, Text, Float, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class SystemLog(Base):
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(String, default="INFO") # INFO, WARNING, ERROR
    module = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class QueryAnalytics(Base):
    __tablename__ = "query_analytics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    query_text = Column(String, nullable=False)
    response_time_ms = Column(Float, nullable=False)
    retrieved_count = Column(Integer, default=0)
    llm_provider = Column(String, default="gemini")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
