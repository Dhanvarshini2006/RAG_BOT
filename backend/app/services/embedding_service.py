import math
import re
import hashlib
import time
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


def _get_sentinel_file() -> Path:
    return Path(settings.VECTORSTORE_DIR) / ".embedding_provider"


def _get_saved_provider() -> str:
    sentinel = _get_sentinel_file()
    if sentinel.exists():
        return sentinel.read_text().strip()
    return ""


def _save_provider(provider_name: str):
    sentinel = _get_sentinel_file()
    sentinel.parent.mkdir(parents=True, exist_ok=True)
    sentinel.write_text(provider_name)


def _wipe_index_if_provider_changed(new_provider: str):
    """Delete persisted FAISS index if embedding provider changed to avoid dimension mismatch."""
    saved = _get_saved_provider()
    if saved and saved != new_provider:
        faiss_dir = Path(settings.VECTORSTORE_DIR) / "faiss"
        for fname in ["index.faiss", "index.pkl"]:
            fpath = faiss_dir / fname
            if fpath.exists():
                try:
                    fpath.unlink()
                    print(f"EmbeddingService: Removed stale FAISS file '{fname}' (provider changed: {saved} -> {new_provider})")
                except Exception as e:
                    print(f"EmbeddingService: Could not remove {fname}: {e}")
        print("EmbeddingService: [WARN] Vector index cleared due to embedding provider change. Documents should be re-indexed.")
    _save_provider(new_provider)


class SentenceTransformerEmbeddings(Embeddings):
    """Local dense embeddings backed by sentence-transformers (zero external API cost)."""

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> List[float]:
        vec = self.model.encode(text, normalize_embeddings=True)
        return vec.tolist()


class RateLimitedEmbeddings(Embeddings):
    """Wraps a remote embedding provider with batching and automatic HTTP 429 retry/backoff."""

    def __init__(self, inner: Embeddings, batch_size: int = 25, max_retries: int = 6):
        self.inner = inner
        self.batch_size = batch_size
        self.max_retries = max_retries

    @staticmethod
    def _is_rate_limit_error(err: Exception) -> bool:
        msg = str(err).lower()
        return any(k in msg for k in ("429", "resourceexhausted", "resource_exhausted", "quota", "rate limit", "rate_limit"))

    @staticmethod
    def _extract_retry_seconds(err: Exception, default_wait: float) -> float:
        msg = str(err)
        m = re.search(r"retry in\s+([0-9]+(?:\.[0-9]+)?)s", msg, flags=re.IGNORECASE)
        if m:
            return min(65.0, max(1.0, float(m.group(1)) + 1.0))
        m2 = re.search(r"retry_delay\s*\{\s*seconds:\s*([0-9]+)", msg, flags=re.IGNORECASE)
        if m2:
            return min(65.0, max(1.0, float(m2.group(1)) + 1.0))
        return min(65.0, default_wait)

    def _call_with_retry(self, fn):
        wait = 3.0
        for attempt in range(self.max_retries + 1):
            try:
                return fn()
            except Exception as e:
                if not self._is_rate_limit_error(e) or attempt >= self.max_retries:
                    raise
                delay = self._extract_retry_seconds(e, wait)
                print(f"EmbeddingService: Rate limit hit (attempt {attempt + 1}/{self.max_retries}); retrying in {delay:.1f}s...")
                time.sleep(delay)
                wait = min(60.0, wait * 2.0)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        all_vectors: List[List[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            if i > 0:
                time.sleep(0.5)
            batch_vecs = self._call_with_retry(lambda b=batch: self.inner.embed_documents(b))
            all_vectors.extend(batch_vecs)
        return all_vectors

    def embed_query(self, text: str) -> List[float]:
        return self._call_with_retry(lambda: self.inner.embed_query(text))


class PurePythonEmbeddings(Embeddings):
    """Pure Python TF-IDF / Hashing vectorizer -- zero native DLL dependencies, works offline on any platform.
    Used as fallback when no neural embedding provider is available."""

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

    def reset(self):
        self._embeddings = None

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = self._initialize_embeddings()
        return self._embeddings

    def _try_gemini_embeddings(self, is_placeholder) -> Embeddings | None:
        if (
            GoogleGenerativeAIEmbeddings is not None
            and settings.GEMINI_API_KEY
            and not is_placeholder(settings.GEMINI_API_KEY)
        ):
            for gemini_model in ["models/gemini-embedding-001", "models/text-embedding-004"]:
                try:
                    emb = RateLimitedEmbeddings(
                        GoogleGenerativeAIEmbeddings(
                            model=gemini_model,
                            google_api_key=settings.GEMINI_API_KEY,
                        ),
                        batch_size=25,
                    )
                    emb.embed_query("test")
                    _wipe_index_if_provider_changed(gemini_model)
                    print(f"EmbeddingService: [OK] Using Google Gemini Embeddings ({gemini_model}) with rate-limit retry")
                    return emb
                except Exception as e:
                    print(f"EmbeddingService: Gemini embedding {gemini_model} unavailable ({e}), trying next...")
        return None

    def _try_openai_embeddings(self, is_placeholder) -> Embeddings | None:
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
                _wipe_index_if_provider_changed("openai-embedding-3-small")
                print("EmbeddingService: [OK] Using OpenAI Embeddings (text-embedding-3-small)")
                return emb
            except Exception as e:
                print(f"EmbeddingService: OpenAI embeddings unavailable ({e}), trying next...")
        return None

    def _try_huggingface_embeddings(self) -> Embeddings | None:
        model_name = settings.EMBEDDING_MODEL_NAME or "sentence-transformers/all-MiniLM-L6-v2"
        try:
            emb = SentenceTransformerEmbeddings(model_name)
            emb.embed_query("test")
            _wipe_index_if_provider_changed(f"hf:{model_name}")
            print(f"EmbeddingService: [OK] Using Local SentenceTransformers ({model_name})")
            return emb
        except Exception as e:
            print(f"EmbeddingService: Local SentenceTransformers unavailable ({e}), trying fallback...")
        return None

    def _initialize_embeddings(self) -> Embeddings:
        """Initialize the best available embedding model based on EMBEDDING_PROVIDER."""
        is_placeholder = lambda key: not key or "your-" in key.lower() or "placeholder" in key.lower()
        preferred = (settings.EMBEDDING_PROVIDER or "huggingface").lower()

        if preferred == "openai":
            attempts = [
                lambda: self._try_openai_embeddings(is_placeholder),
                lambda: self._try_gemini_embeddings(is_placeholder),
                self._try_huggingface_embeddings,
            ]
        elif preferred == "gemini":
            attempts = [
                lambda: self._try_gemini_embeddings(is_placeholder),
                self._try_huggingface_embeddings,
                lambda: self._try_openai_embeddings(is_placeholder),
            ]
        else:
            # Default: local HuggingFace SentenceTransformers -> Gemini -> OpenAI
            attempts = [
                self._try_huggingface_embeddings,
                lambda: self._try_gemini_embeddings(is_placeholder),
                lambda: self._try_openai_embeddings(is_placeholder),
            ]

        for loader in attempts:
            emb = loader()
            if emb is not None:
                return emb

        # --- Fallback: Pure Python TF-IDF Hashing ---
        _wipe_index_if_provider_changed("pure-python-tfidf")
        print(
            "EmbeddingService: [WARN] Using PurePython (TF-IDF hash) embeddings -- RAG quality will be limited.\n"
            "    Configure SentenceTransformers cache, GEMINI_API_KEY, or OPENAI_API_KEY for semantic search."
        )
        return PurePythonEmbeddings()

    def embed_query(self, text: str) -> List[float]:
        return self.embeddings.embed_query(text)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self.embeddings.embed_documents(texts)


embedding_service = EmbeddingService()
