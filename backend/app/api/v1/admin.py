from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.api.deps import get_admin_user
from app.models.user import User
from app.models.document import Document
from app.models.analytics import SystemLog
from app.schemas.user import UserResponse
from app.schemas.document import DocumentResponse
from app.schemas.analytics import SystemLogResponse
from app.services.vectorstore_service import vectorstore_service
from pydantic import BaseModel

router = APIRouter(prefix="/admin", tags=["Admin Portal"])

class VectorConfigUpdate(BaseModel):
    store_type: str # "chroma" or "faiss"

@router.get("/users", response_model=List[UserResponse])
def get_all_users(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    return db.query(User).all()

@router.put("/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    return {"message": f"User active state set to {user.is_active}"}

@router.get("/files", response_model=List[DocumentResponse])
def get_all_files(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    return db.query(Document).order_by(Document.id.desc()).all()

@router.get("/logs", response_model=List[SystemLogResponse])
def get_system_logs(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    return db.query(SystemLog).order_by(SystemLog.id.desc()).limit(100).all()

@router.post("/vector-store/switch")
def switch_vector_store(
    config: VectorConfigUpdate,
    admin: User = Depends(get_admin_user)
):
    if config.store_type not in ["chroma", "faiss"]:
        raise HTTPException(status_code=400, detail="Invalid store type. Use 'chroma' or 'faiss'")
    if config.store_type == "chroma":
        raise HTTPException(status_code=400, detail="Chroma is unavailable on this system (onnxruntime DLL issue). Use 'faiss'.")
    return {"message": f"Vector Store is already using FAISS (the only supported store on this system)."}
