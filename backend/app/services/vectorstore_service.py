import os
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from app.core.config import settings
from app.services.embedding_service import embedding_service
from langchain_community.vectorstores import FAISS
from langchain.schema import Document as LCDocument


def _import_chroma():
    try:
        from langchain_chroma import Chroma
        return Chroma
    except ImportError:
        try:
            from langchain_community.vectorstores import Chroma
            return Chroma
        except ImportError:
            return None


class VectorStoreService:
    def __init__(self):
        self._vectorstore = None
        self._active_type: Optional[str] = None

    @property
    def persist_directory(self) -> str:
        return str(settings.VECTORSTORE_DIR)

    @property
    def active_type(self) -> str:
        configured = (self._active_type or settings.VECTORSTORE_TYPE or "faiss").lower()
        return configured if configured in ("chroma", "faiss") else "faiss"

    def reset(self):
        self._vectorstore = None
        self._active_type = None

    def _get_faiss(self):
        faiss_dir = os.path.join(self.persist_directory, "faiss")
        index_file = os.path.join(faiss_dir, "index.faiss")
        if os.path.exists(index_file):
            try:
                return FAISS.load_local(
                    folder_path=faiss_dir,
                    embeddings=embedding_service.embeddings,
                    allow_dangerous_deserialization=True,
                )
            except Exception as e:
                print(f"Failed to load existing FAISS index ({e}), creating new one.")

        os.makedirs(faiss_dir, exist_ok=True)
        dummy_doc = [LCDocument(page_content="initialization placeholder", metadata={"init": True})]
        faiss_store = FAISS.from_documents(dummy_doc, embedding_service.embeddings)
        faiss_store.save_local(faiss_dir)
        return faiss_store

    def _get_chroma(self):
        Chroma = _import_chroma()
        if Chroma is None:
            raise RuntimeError("Chroma vector store package is unavailable")
        chroma_dir = os.path.join(self.persist_directory, "chroma")
        os.makedirs(chroma_dir, exist_ok=True)
        return Chroma(
            collection_name="smart_document_rag",
            embedding_function=embedding_service.embeddings,
            persist_directory=chroma_dir,
        )

    @property
    def vectorstore(self):
        if self._vectorstore is None:
            if self.active_type == "chroma":
                try:
                    self._vectorstore = self._get_chroma()
                except Exception as e:
                    print(f"Chroma initialization failed ({e}); falling back to FAISS.")
                    self._active_type = "faiss"
                    settings.VECTORSTORE_TYPE = "faiss"
                    self._vectorstore = self._get_faiss()
            else:
                self._active_type = "faiss"
                self._vectorstore = self._get_faiss()
        return self._vectorstore

    def _save(self):
        if self.active_type == "faiss":
            faiss_dir = os.path.join(self.persist_directory, "faiss")
            os.makedirs(faiss_dir, exist_ok=True)
            self.vectorstore.save_local(faiss_dir)

    def switch_store(self, store_type: str, db=None) -> Dict[str, Any]:
        store_type = store_type.lower().strip()
        if store_type not in ("chroma", "faiss"):
            raise ValueError("Invalid store type. Use 'chroma' or 'faiss'.")

        if store_type == "chroma" and _import_chroma() is None:
            raise RuntimeError("ChromaDB dependencies are not installed.")

        self._active_type = store_type
        settings.VECTORSTORE_TYPE = store_type
        self._vectorstore = None

        # Force initialization (may fall back to faiss if chroma fails at runtime)
        _ = self.vectorstore

        reindexed = None
        if db is not None and self.get_total_chunks() == 0:
            reindexed = self.reindex_all_documents(db)

        return {
            "active_store": self.active_type,
            "total_chunks": self.get_total_chunks(),
            "reindexed": reindexed,
        }

    def add_document_chunks(self, document_id: int, document_name: str, chunks: List[Dict[str, Any]]) -> int:
        """Add chunks for a document into the active vector store."""
        lc_docs = []
        ids = []
        for chunk in chunks:
            chunk_index = chunk.get("chunk_index", 0)
            metadata = {
                "document_id": int(document_id),
                "document_name": str(document_name),
                "page_number": int(chunk.get("page_number", 1)),
                "chunk_index": int(chunk_index),
            }
            lc_docs.append(LCDocument(page_content=chunk["content"], metadata=metadata))
            ids.append(f"doc_{document_id}_chunk_{chunk_index}")

        if not lc_docs:
            return 0

        if self.active_type == "chroma":
            # Replace any stale chunks for this document_id first
            self.delete_document(document_id)
            self.vectorstore.add_documents(lc_docs, ids=ids)
        else:
            self.vectorstore.add_documents(lc_docs)
            self._save()
        return len(lc_docs)

    def get_total_chunks(self) -> int:
        """Returns the number of indexed document chunks (excluding init placeholder)."""
        try:
            if self.active_type == "chroma":
                return int(self.vectorstore._collection.count())
            doc_dict = getattr(self.vectorstore.docstore, "_dict", {})
            return sum(1 for doc in doc_dict.values() if not doc.metadata.get("init"))
        except Exception:
            return 0

    def similarity_search_with_score(
        self,
        query: str,
        top_k: int = 4,
        document_ids: Optional[List[int]] = None,
    ) -> List[Tuple[LCDocument, float]]:
        """Retrieves top-k documents with normalized similarity scores."""
        try:
            if self.active_type == "chroma":
                total = self.get_total_chunks()
                if total == 0:
                    return []
                k = min(top_k, total)
                where_filter = None
                if document_ids is not None and len(document_ids) > 0:
                    if len(document_ids) == 1:
                        where_filter = {"document_id": int(document_ids[0])}
                    else:
                        where_filter = {"document_id": {"$in": [int(d) for d in document_ids]}}

                results = self.vectorstore.similarity_search_with_score(
                    query,
                    k=k,
                    filter=where_filter,
                )
            else:
                total_chunks = len(getattr(self.vectorstore.docstore, "_dict", {}))
                fetch_count = max(50, total_chunks)

                def metadata_filter(m: dict) -> bool:
                    if m.get("init"):
                        return False
                    if document_ids is not None and len(document_ids) > 0:
                        return m.get("document_id") in document_ids
                    return True

                results = self.vectorstore.similarity_search_with_score(
                    query,
                    k=top_k,
                    filter=metadata_filter,
                    fetch_k=fetch_count,
                )

            formatted_results = []
            for doc, score in results:
                similarity = max(0.0, min(1.0, 1.0 / (1.0 + float(score))))
                formatted_results.append((doc, round(similarity, 4)))
            return formatted_results[:top_k]

        except Exception as e:
            print(f"Error in vector search: {e}")
            return []

    def get_fallback_chunks(
        self,
        document_ids: Optional[List[int]] = None,
        limit: int = 5,
    ) -> List[Tuple[LCDocument, float]]:
        """Retrieves initial document chunks for specified document_ids (or all docs)."""
        try:
            matched: List[LCDocument] = []
            if self.active_type == "chroma":
                where_filter = None
                if document_ids is not None and len(document_ids) > 0:
                    if len(document_ids) == 1:
                        where_filter = {"document_id": int(document_ids[0])}
                    else:
                        where_filter = {"document_id": {"$in": [int(d) for d in document_ids]}}
                raw = self.vectorstore._collection.get(
                    where=where_filter,
                    include=["documents", "metadatas"],
                )
                docs = raw.get("documents") or []
                metas = raw.get("metadatas") or []
                for content, meta in zip(docs, metas):
                    if content:
                        matched.append(LCDocument(page_content=content, metadata=meta or {}))
            else:
                doc_dict = getattr(self.vectorstore.docstore, "_dict", {})
                for doc in doc_dict.values():
                    if doc.metadata.get("init"):
                        continue
                    if document_ids is not None and len(document_ids) > 0:
                        if doc.metadata.get("document_id") not in document_ids:
                            continue
                    matched.append(doc)

            matched.sort(key=lambda d: (d.metadata.get("document_id", 0), d.metadata.get("chunk_index", 0)))
            return [(d, 0.5) for d in matched[:limit]]
        except Exception as e:
            print(f"Error retrieving fallback chunks: {e}")
            return []

    def delete_document(self, document_id: int):
        """Removes all vector embeddings matching document_id."""
        try:
            if self.active_type == "chroma":
                self.vectorstore._collection.delete(where={"document_id": int(document_id)})
                return

            faiss_dir = os.path.join(self.persist_directory, "faiss")
            if not os.path.exists(os.path.join(faiss_dir, "index.faiss")):
                return

            all_docs = self.vectorstore.docstore._dict
            remaining_docs = [
                doc for doc in all_docs.values()
                if doc.metadata.get("document_id") != document_id and not doc.metadata.get("init")
            ]

            placeholder = [LCDocument(page_content="initialization placeholder", metadata={"init": True})]
            docs_to_index = remaining_docs if remaining_docs else placeholder
            self._vectorstore = FAISS.from_documents(docs_to_index, embedding_service.embeddings)
            self._save()

        except Exception as e:
            print(f"Delete vector error: {e}")

    def reindex_all_documents(self, db, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Re-indexes documents from DB & disk into the active vector store without duplicating chunks."""
        from app.models.document import Document
        from app.services.doc_processor import doc_processor

        query = db.query(Document)
        if user_id is not None:
            query = query.filter(Document.user_id == user_id)
        docs = query.all()

        reindexed_count = 0
        total_chunks = 0
        errors = []

        print(f"VectorStoreService ({self.active_type}): Starting re-indexing for {len(docs)} document records...")

        for doc in docs:
            # Clear existing chunks for this document before re-adding to avoid duplicates
            self.delete_document(doc.id)

            file_path = Path(doc.file_path)
            if not file_path.is_absolute():
                file_path = settings.BASE_DIR / doc.file_path

            if not file_path.exists():
                alt_path = settings.UPLOAD_DIR / Path(doc.file_path).name
                if alt_path.exists():
                    file_path = alt_path
                else:
                    errors.append(f"File not found on disk for doc id={doc.id} ({doc.original_filename})")
                    continue

            try:
                _, chunks = doc_processor.process_file(str(file_path), doc.file_type)
                if chunks:
                    self.add_document_chunks(
                        document_id=doc.id,
                        document_name=doc.original_filename,
                        chunks=chunks,
                    )
                    doc.chunk_count = len(chunks)
                    doc.status = "processed"
                    reindexed_count += 1
                    total_chunks += len(chunks)
                else:
                    print(f"VectorStoreService: No chunks generated for doc id={doc.id}")
            except Exception as e:
                err_msg = f"Failed to re-index doc id={doc.id} '{doc.original_filename}': {e}"
                print(f"VectorStoreService: {err_msg}")
                errors.append(err_msg)

        try:
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"VectorStoreService: Error committing DB updates: {e}")

        print(f"VectorStoreService: Re-indexing complete: {reindexed_count} docs, {total_chunks} chunks.")
        return {
            "indexed_docs": reindexed_count,
            "total_chunks": total_chunks,
            "errors": errors,
        }


vectorstore_service = VectorStoreService()
