import os
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.services.embedding_service import embedding_service, PurePythonEmbeddings
from app.services.vectorstore_service import vectorstore_service
from app.main import app


@pytest.fixture(scope="session")
def test_workspace():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_path = Path(tmpdir)
        upload_dir = tmp_path / "uploads"
        vector_dir = tmp_path / "vectorstore"
        upload_dir.mkdir(parents=True, exist_ok=True)
        vector_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_path / "test_app.db"
        db_url = f"sqlite:///{db_path.as_posix()}"

        # Override settings paths for isolated test execution
        orig_upload = settings.UPLOAD_DIR
        orig_vector = settings.VECTORSTORE_DIR
        orig_vs_type = settings.VECTORSTORE_TYPE
        orig_chunk_size = settings.DEFAULT_CHUNK_SIZE
        orig_chunk_overlap = settings.DEFAULT_CHUNK_OVERLAP
        orig_gemini_key = settings.GEMINI_API_KEY
        orig_openai_key = settings.OPENAI_API_KEY

        settings.UPLOAD_DIR = upload_dir
        settings.VECTORSTORE_DIR = vector_dir
        settings.VECTORSTORE_TYPE = "faiss"
        settings.GEMINI_API_KEY = ""
        settings.OPENAI_API_KEY = ""

        # Use deterministic offline embeddings in unit/integration tests
        embedding_service._embeddings = PurePythonEmbeddings(vector_dim=384)
        vectorstore_service.reset()

        engine = create_engine(db_url, connect_args={"check_same_thread": False})
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        yield {
            "client": TestClient(app),
            "SessionLocal": TestingSessionLocal,
            "tmp_path": tmp_path,
        }

        app.dependency_overrides.clear()
        vectorstore_service.reset()
        embedding_service.reset()
        settings.UPLOAD_DIR = orig_upload
        settings.VECTORSTORE_DIR = orig_vector
        settings.VECTORSTORE_TYPE = orig_vs_type
        settings.DEFAULT_CHUNK_SIZE = orig_chunk_size
        settings.DEFAULT_CHUNK_OVERLAP = orig_chunk_overlap
        settings.GEMINI_API_KEY = orig_gemini_key
        settings.OPENAI_API_KEY = orig_openai_key
        engine.dispose()


@pytest.fixture(scope="session")
def client(test_workspace):
    return test_workspace["client"]
