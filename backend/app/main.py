from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1 import api_v1_router
from app import models # Ensure all SQLAlchemy models are registered

# Create DB tables automatically on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Smart Document RAG Assistant Backend API with Gemini, LangChain & ChromaDB/FAISS",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_v1_router, prefix=settings.API_V1_STR)

@app.on_event("startup")
def startup_event():
    """Ensure vectorstore index contains existing documents from database."""
    try:
        from app.core.database import SessionLocal
        from app.services.vectorstore_service import vectorstore_service
        total = vectorstore_service.get_total_chunks()
        if total == 0:
            print("Startup: Vector index is empty. Auto-indexing existing documents from database...")
            db = SessionLocal()
            try:
                res = vectorstore_service.reindex_all_documents(db)
                print(f"Startup: Auto-indexed {res.get('indexed_docs', 0)} documents ({res.get('total_chunks', 0)} chunks).")
            finally:
                db.close()
    except Exception as e:
        print(f"Startup check warning: {e}")

@app.get("/")
def root():
    return {
        "app": settings.PROJECT_NAME,
        "status": "online",
        "docs": "/docs",
        "api_v1": settings.API_V1_STR
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
