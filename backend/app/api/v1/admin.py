import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.core.database import get_db
from app.api.deps import get_admin_user
from app.models.user import User
from app.models.document import Document
from app.models.analytics import SystemLog
from app.models.system_config import SystemConfig
from app.schemas.user import UserResponse
from app.schemas.document import DocumentResponse
from app.schemas.analytics import SystemLogResponse
from app.services.vectorstore_service import vectorstore_service
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/admin", tags=["Admin Portal"])


class VectorConfigUpdate(BaseModel):
    store_type: str  # "chroma" or "faiss"


class RoleUpdate(BaseModel):
    role: str  # "user" or "admin"


@router.get("/users", response_model=List[UserResponse])
def get_all_users(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    return db.query(User).all()


@router.put("/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own admin account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    analytics_service.log_event(db, "INFO", "admin.users", f"Admin {admin.id} set user {user_id} active={user.is_active}")
    return {"message": f"User active state set to {user.is_active}", "is_active": user.is_active}


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    role_in: RoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if role_in.role not in ("user", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role. Use 'user' or 'admin'")
    if user_id == admin.id and role_in.role != "admin":
        raise HTTPException(status_code=400, detail="Cannot demote your own admin account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role_in.role
    db.commit()
    analytics_service.log_event(db, "INFO", "admin.users", f"Admin {admin.id} updated user {user_id} role to '{role_in.role}'")
    return {"message": f"User role updated to {user.role}", "role": user.role}


@router.get("/files", response_model=List[DocumentResponse])
def get_all_files(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    return db.query(Document).order_by(Document.id.desc()).all()


@router.delete("/files/{document_id}")
def admin_delete_file(
    document_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except Exception:
            pass
    vectorstore_service.delete_document(doc.id)
    db.delete(doc)
    db.commit()
    analytics_service.log_event(db, "INFO", "admin.files", f"Admin {admin.id} deleted document {document_id}")
    return {"message": "Document deleted"}


@router.get("/logs", response_model=List[SystemLogResponse])
def get_system_logs(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    return db.query(SystemLog).order_by(SystemLog.id.desc()).limit(100).all()


@router.get("/vector-store")
def get_vector_store_status(
    admin: User = Depends(get_admin_user),
):
    return {
        "active_store": vectorstore_service.active_type,
        "total_chunks": vectorstore_service.get_total_chunks(),
    }


@router.post("/vector-store/switch")
def switch_vector_store(
    config: VectorConfigUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if config.store_type not in ["chroma", "faiss"]:
        raise HTTPException(status_code=400, detail="Invalid store type. Use 'chroma' or 'faiss'")

    try:
        result = vectorstore_service.switch_store(config.store_type, db=db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    existing = db.query(SystemConfig).filter(SystemConfig.key == "vectorstore_type").first()
    if existing:
        existing.value = result["active_store"]
    else:
        db.add(SystemConfig(key="vectorstore_type", value=result["active_store"]))
    db.commit()

    analytics_service.log_event(
        db, "INFO", "admin.vectorstore", f"Switched active vector store to {result['active_store'].upper()}"
    )
    return {
        "message": f"Vector Store switched to {result['active_store'].upper()}",
        **result,
    }
