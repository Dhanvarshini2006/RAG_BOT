import os
import math
import re
import hashlib
from typing import List
from pathlib import Path
from app.core.config import settings

try:
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
except ImportError:
    GoogleGenerativeAIEmbeddings = None

try:
    from langchain_openai import OpenAIEmbeddings
except ImportError:
    OpenAIEmbeddings = None

from langchain_core.embeddings import Embeddings


# --- Embedding dimension sentinel file ---
# Stores which provider was last used so we can detect provider changes
# and wipe stale FAISS index to prevent dimension mismatch errors.
_SENTINEL_FILE = settings.VECTORSTORE_DIR / ".embedding_provider"


def _get_saved_provider() -> str:
    if _SENTINEL_FILE.exists():
        return _SENTINEL_FILE.read_text().strip()
    return ""


def _save_provider(provider_name: str):
    _SENTINEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    _SENTINEL_FILE.write_text(provider_name)


def _wipe_faiss_index_if_provider_changed(new_provider: str):
    """Delete the FAISS index if embedding provider has changed to avoid dimension mismatch."""
    saved = _get_saved_provider()
    if saved and saved != new_provider:
        faiss_dir = settings.VECTORSTORE_DIR / "faiss"
        for fname in ["index.faiss", "index.pkl"]:
            fpath = faiss_dir / fname
            if fpath.exists():
                try:
                    fpath.unlink()
                    print(f"EmbeddingService: Removed stale FAISS file '{fname}' (provider changed: {saved} -> {new_provider})")
                except Exception as e:
                    print(f"EmbeddingService: Could not remove {fname}: {e}")
        print("EmbeddingService: [WARN] FAISS index cleared due to embedding provider change. Documents should be re-indexed.")
    _save_provider(new_provider)


class PurePythonEmbeddings(Embeddings):
    """Pure Python TF-IDF / Hashing vectorizer -- zero native DLL dependencies, works on any platform.
    Used as fallback when no real embedding provider is available."""

    def __init__(self, vector_dim: int = 384):
        self.vector_dim = vector_dim

    def _text_to_vector(self, text: str) -> List[float]:
        tokens = re.findall(r'\w+', text.lower())
        vec = [0.0] * self.vector_dim
        if not tokens:
            return vec
        for token in tokens:
            h = int(hashlib.md5(token.encode('utf-8')).hexdigest()[:8], 16)
            idx = h % self.vector_dim
            vec[idx] += 1.0
        magnitude = math.sqrt(sum(v * v for v in vec))
        if magnitude > 0:
            vec = [v / magnitude for v in vec]
        return vec

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._text_to_vector(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._text_to_vector(text)


class EmbeddingService:
    def __init__(self):
        self._embeddings = None

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = self._initialize_embeddings()
        return self._embeddings

    def _initialize_embeddings(self) -> Embeddings:
        """Initialize the best available embedding model.
        Priority: Gemini -> OpenAI -> PurePython (fallback)
        """
        is_placeholder = lambda key: not key or "your-" in key.lower() or "placeholder" in key.lower()

        # --- Option 1: Google Gemini Embeddings (best quality, free tier, uses existing key) ---
        if (
            GoogleGenerativeAIEmbeddings is not None
            and settings.GEMINI_API_KEY
            and not is_placeholder(settings.GEMINI_API_KEY)
        ):
            for gemini_model in ["models/gemini-embedding-001", "models/gemini-embedding-2", "models/text-embedding-004"]:
                try:
                    emb = GoogleGenerativeAIEmbeddings(
                        model=gemini_model,
                        google_api_key=settings.GEMINI_API_KEY,
                    )
                    # Warm-up test to confirm connectivity
                    emb.embed_query("test")
                    _wipe_faiss_index_if_provider_changed(gemini_model)
                    print(f"EmbeddingService: [OK] Using Google Gemini Embeddings ({gemini_model})")
                    return emb
                except Exception as e:
                    print(f"EmbeddingService: Gemini embedding {gemini_model} unavailable ({e}), trying next...")

        # --- Option 2: OpenAI Embeddings ---
        if (
            OpenAIEmbeddings is not None
            and settings.OPENAI_API_KEY
            and not is_placeholder(settings.OPENAI_API_KEY)
        ):
            try:
                emb = OpenAIEmbeddings(
                    openai_api_key=settings.OPENAI_API_KEY,
                    model="text-embedding-3-small",
                )
                emb.embed_query("test")
                _wipe_faiss_index_if_provider_changed("openai-embedding-3-small")
                print("EmbeddingService: [OK] Using OpenAI Embeddings (text-embedding-3-small)")
                return emb
            except Exception as e:
                print(f"EmbeddingService: OpenAI embeddings unavailable ({e}), falling back to PurePython...")

        # --- Fallback: Pure Python TF-IDF Hashing ---
        _wipe_faiss_index_if_provider_changed("pure-python-tfidf")
        print(
            "EmbeddingService: [WARN] Using PurePython (TF-IDF hash) embeddings -- RAG quality will be limited.\n"
            "    Set GEMINI_API_KEY or OPENAI_API_KEY in backend/.env for semantic search."
        )
        return PurePythonEmbeddings()

    def embed_query(self, text: str) -> List[float]:
        return self.embeddings.embed_query(text)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self.embeddings.embed_documents(texts)


embedding_service = EmbeddingService()
