from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.user import User
from app.models.document import Document
from app.models.chat import ChatSession, ChatMessage
from app.models.analytics import SystemLog, QueryAnalytics
from app.schemas.analytics import DashboardStats

class AnalyticsService:
    def log_event(self, db: Session, level: str, module: str, message: str):
        log = SystemLog(level=level, module=module, message=message)
        db.add(log)
        db.commit()

    def record_query(self, db: Session, user_id: int, query_text: str, response_time_ms: float, count: int, llm_provider: str):
        qa = QueryAnalytics(
            user_id=user_id,
            query_text=query_text,
            response_time_ms=response_time_ms,
            retrieved_count=count,
            llm_provider=llm_provider
        )
        db.add(qa)
        db.commit()

    def get_dashboard_stats(self, db: Session) -> DashboardStats:
        total_users = db.query(User).count()
        total_documents = db.query(Document).count()
        total_chats = db.query(ChatSession).count()
        total_queries = db.query(QueryAnalytics).count()

        # Total storage in MB
        total_bytes = db.query(func.sum(Document.file_size)).scalar() or 0
        total_storage_mb = round(total_bytes / (1024 * 1024), 2)

        # Avg response time
        avg_time = db.query(func.avg(QueryAnalytics.response_time_ms)).scalar() or 0.0

        # Files by type breakdown
        files_by_type = {}
        for file_type, count in db.query(Document.file_type, func.count(Document.id)).group_by(Document.file_type).all():
            files_by_type[file_type] = count

        # Recent queries
        recent = db.query(QueryAnalytics.query_text).order_by(QueryAnalytics.id.desc()).limit(5).all()
        recent_queries = [r[0] for r in recent]

        return DashboardStats(
            total_users=total_users,
            total_documents=total_documents,
            total_chats=total_chats,
            total_queries=total_queries,
            total_storage_mb=total_storage_mb,
            avg_response_time_ms=round(avg_time, 2),
            files_by_type=files_by_type,
            recent_queries=recent_queries
        )

analytics_service = AnalyticsService()
