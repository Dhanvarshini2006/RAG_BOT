from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.api.v1 import api_v1_router
from app import models  # Ensure all SQLAlchemy models are registered

# Create DB tables automatically on startup
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Hydrate persisted settings and ensure vectorstore index contains existing documents."""
    try:
        from app.api.v1.settings import apply_persisted_settings
        from app.services.vectorstore_service import vectorstore_service

        db = SessionLocal()
        try:
            apply_persisted_settings(db)
            total = vectorstore_service.get_total_chunks()
            if total == 0:
                print("Startup: Vector index is empty. Auto-indexing existing documents from database...")
                res = vectorstore_service.reindex_all_documents(db)
                print(
                    f"Startup: Auto-indexed {res.get('indexed_docs', 0)} documents "
                    f"({res.get('total_chunks', 0)} chunks)."
                )
        finally:
            db.close()
    except Exception as e:
        print(f"Startup check warning: {e}")

    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Smart Document RAG Assistant Backend API with Gemini, LangChain & ChromaDB/FAISS",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS (supports comma-separated CORS_ORIGINS for Vercel production domains)
_cors_origins = [
    origin.strip()
    for origin in (settings.CORS_ORIGINS or "*").split(",")
    if origin.strip()
] or ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_v1_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "app": settings.PROJECT_NAME,
        "status": "online",
        "docs": "/docs",
        "api_v1": settings.API_V1_STR,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
