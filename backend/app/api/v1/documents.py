import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.document import Document
from app.schemas.document import DocumentResponse, DocumentSummaryResponse
from app.services.doc_processor import doc_processor
from app.services.vectorstore_service import vectorstore_service
from app.services.rag_service import rag_service
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "csv"}

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    filename = file.filename
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed: PDF, DOCX, TXT, CSV"
        )

    # Read bytes and validate max size
    file_bytes = await file.read()
    file_size = len(file_bytes)
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB"
        )

    # Save to disk
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    saved_path = os.path.join(settings.UPLOAD_DIR, unique_name)
    with open(saved_path, "wb") as f:
        f.write(file_bytes)

    # Extract text & chunk
    try:
        raw_text, chunks = doc_processor.process_file(saved_path, ext)
        summary, keywords = rag_service.summarize_text(raw_text)
    except Exception as e:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process file: {str(e)}"
        )

    # Save DB record
    doc_record = Document(
        filename=unique_name,
        original_filename=filename,
        file_path=saved_path,
        file_type=ext,
        file_size=file_size,
        chunk_count=len(chunks),
        summary=summary,
        keywords=", ".join(keywords),
        status="processed",
        user_id=current_user.id
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    # Vector store indexing
    try:
        vectorstore_service.add_document_chunks(
            document_id=doc_record.id,
            document_name=filename,
            chunks=chunks
        )
    except Exception as e:
        doc_record.status = "error"
        db.commit()
        analytics_service.log_event(db, "ERROR", "documents.upload", f"Vector store indexing error for doc {doc_record.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processed but vector store indexing failed: {str(e)}"
        )

    analytics_service.log_event(db, "INFO", "documents.upload", f"User {current_user.id} uploaded document '{filename}' ({len(chunks)} chunks)")
    return doc_record

@router.post("/reindex")
def reindex_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Re-indexes documents in the database into the vector store (scoped to current user unless admin)."""
    scope_user_id = None if current_user.role == "admin" else current_user.id
    result = vectorstore_service.reindex_all_documents(db, user_id=scope_user_id)
    return result

@router.get("", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    docs = db.query(Document).filter(Document.user_id == current_user.id).order_by(Document.id.desc()).all()
    return docs

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete disk file
    if os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except Exception:
            pass

    # Vector store delete
    vectorstore_service.delete_document(doc.id)

    db.delete(doc)
    db.commit()
    analytics_service.log_event(db, "INFO", "documents.delete", f"Deleted document {document_id}")
    return None

@router.get("/{document_id}/summary", response_model=DocumentSummaryResponse)
def get_document_summary(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    keywords_list = [k.strip() for k in doc.keywords.split(",")] if doc.keywords else []
    return DocumentSummaryResponse(
        document_id=doc.id,
        filename=doc.original_filename,
        summary=doc.summary or "No summary available.",
        keywords=keywords_list
    )
