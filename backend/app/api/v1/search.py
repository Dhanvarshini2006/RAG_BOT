from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.document import Document
from app.models.chat import ChatMessage, ChatSession

router = APIRouter(prefix="/search", tags=["Search"])

@router.get("")
def search_documents_and_chats(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    search_term = f"%{q}%"

    # Search User's Documents
    docs = db.query(Document).filter(
        Document.user_id == current_user.id,
        (Document.original_filename.ilike(search_term)) | (Document.summary.ilike(search_term)) | (Document.keywords.ilike(search_term))
    ).limit(10).all()

    doc_results = [{
        "id": d.id,
        "filename": d.original_filename,
        "file_type": d.file_type,
        "summary": d.summary,
        "created_at": d.created_at
    } for d in docs]

    # Search User's Chat Messages
    chat_messages = db.query(ChatMessage, ChatSession.title).join(
        ChatSession, ChatMessage.session_id == ChatSession.id
    ).filter(
        ChatSession.user_id == current_user.id,
        ChatMessage.content.ilike(search_term)
    ).limit(10).all()

    chat_results = [{
        "message_id": msg.id,
        "session_id": msg.session_id,
        "session_title": title,
        "role": msg.role,
        "snippet": msg.content[:200] + ("..." if len(msg.content) > 200 else ""),
        "created_at": msg.created_at
    } for msg, title in chat_messages]

    return {
        "query": q,
        "documents": doc_results,
        "chat_messages": chat_results
    }
