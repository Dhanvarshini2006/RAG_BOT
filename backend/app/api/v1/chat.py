import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.document import Document
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import ChatMessageCreate, ChatMessageResponse, SessionResponse, SourceCitation
from app.services.rag_service import rag_service
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("/sessions", response_model=SessionResponse)
def create_session(
    title: str = "New Conversation",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = ChatSession(title=title, user_id=current_user.id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@router.get("/sessions", response_model=List[SessionResponse])
def get_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = db.query(ChatSession).filter(ChatSession.user_id == current_user.id).order_by(ChatSession.updated_at.desc()).all()
    res = []
    for s in sessions:
        count = db.query(ChatMessage).filter(ChatMessage.session_id == s.id).count()
        res.append(SessionResponse(
            id=s.id,
            title=s.title,
            is_favorite=s.is_favorite,
            created_at=s.created_at,
            updated_at=s.updated_at,
            message_count=count
        ))
    return res

@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(session)
    db.commit()
    return None

@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageResponse])
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()).all()
    
    result = []
    for msg in messages:
        citations = []
        if msg.citations_json:
            try:
                raw_cits = json.loads(msg.citations_json)
                citations = [SourceCitation(**c) for c in raw_cits]
            except Exception:
                pass
        result.append(ChatMessageResponse(
            id=msg.id,
            session_id=msg.session_id,
            role=msg.role,
            content=msg.content,
            citations=citations,
            created_at=msg.created_at
        ))
    return result

@router.post("/message", response_model=ChatMessageResponse)
def send_chat_message(
    msg_in: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Retrieve or create session
    if msg_in.session_id:
        session = db.query(ChatSession).filter(ChatSession.id == msg_in.session_id, ChatSession.user_id == current_user.id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
    else:
        # Auto-create title from first few words
        title = msg_in.message[:30] + ("..." if len(msg_in.message) > 30 else "")
        session = ChatSession(title=title, user_id=current_user.id)
        db.add(session)
        db.commit()
        db.refresh(session)

    # Save User message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=msg_in.message
    )
    db.add(user_msg)

    # Fetch previous chat history in this session
    prev_msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at.asc()).all()
    history = [{"role": m.role, "content": m.content} for m in prev_msgs]

    # Scope document_ids to current_user
    target_doc_ids = msg_in.document_ids
    user_has_docs = True
    if not target_doc_ids:
        user_docs = db.query(Document).filter(
            Document.user_id == current_user.id,
            Document.status == "processed"
        ).all()
        target_doc_ids = [d.id for d in user_docs]
        if not target_doc_ids:
            user_has_docs = False

    # If user has no documents and query is not a greeting, provide a clear helpful response
    q_lower = msg_in.message.strip().lower()
    greetings = ["hi", "hello", "hey", "hi!", "hello!", "hey!", "who are you", "what can you do", "help"]
    if not user_has_docs and q_lower not in greetings:
        answer = (
            "📄 **No Documents Uploaded Yet**\n\n"
            "You haven't uploaded any documents to your workspace yet. "
            "Please go to the **Upload Document** tab to upload your PDF, Word, or text files. "
            "Once uploaded, I'll be ready to analyze them and answer all your questions!"
        )
        citations = []
        response_time_ms = 10.0
    else:
        # Generate RAG response via Gemini / OpenAI
        answer, citations, response_time_ms = rag_service.generate_response(
            query=msg_in.message,
            chat_history=history,
            document_ids=target_doc_ids if target_doc_ids else None,
            provider=msg_in.llm_provider
        )

    # Convert citations to JSON string
    citations_data = [c.model_dump() for c in citations]
    citations_json_str = json.dumps(citations_data)

    # Save Assistant message
    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer,
        citations_json=citations_json_str
    )
    db.add(assistant_msg)
    
    # Properly update session timestamp so ordering by updated_at works correctly
    from datetime import datetime, timezone
    session.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(assistant_msg)

    # Record Analytics
    analytics_service.record_query(
        db=db,
        user_id=current_user.id,
        query_text=msg_in.message,
        response_time_ms=response_time_ms,
        count=len(citations),
        llm_provider=msg_in.llm_provider or "gemini"
    )

    return ChatMessageResponse(
        id=assistant_msg.id,
        session_id=session.id,
        role="assistant",
        content=answer,
        citations=citations,
        created_at=assistant_msg.created_at
    )
