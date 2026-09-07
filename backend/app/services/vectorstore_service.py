import os
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from app.core.config import settings
from app.services.embedding_service import embedding_service
from langchain_community.vectorstores import FAISS
from langchain.schema import Document as LCDocument


class VectorStoreService:
    def __init__(self):
        self.persist_directory = str(settings.VECTORSTORE_DIR)
        self._vectorstore = None

    def _get_faiss(self):
        faiss_dir = os.path.join(self.persist_directory, "faiss")
        index_file = os.path.join(faiss_dir, "index.faiss")
        if os.path.exists(index_file):
            try:
                return FAISS.load_local(
                    folder_path=faiss_dir,
                    embeddings=embedding_service.embeddings,
                    allow_dangerous_deserialization=True
                )
            except Exception as e:
                print(f"Failed to load existing FAISS index ({e}), creating new one.")

        # Initialize empty FAISS store with a dummy document
        os.makedirs(faiss_dir, exist_ok=True)
        dummy_doc = [LCDocument(page_content="initialization placeholder", metadata={"init": True})]
        faiss_store = FAISS.from_documents(dummy_doc, embedding_service.embeddings)
        faiss_store.save_local(faiss_dir)
        return faiss_store

    @property
    def vectorstore(self):
        if self._vectorstore is None:
            self._vectorstore = self._get_faiss()
        return self._vectorstore

    def _save(self):
        faiss_dir = os.path.join(self.persist_directory, "faiss")
        os.makedirs(faiss_dir, exist_ok=True)
        self.vectorstore.save_local(faiss_dir)

    def add_document_chunks(self, document_id: int, document_name: str, chunks: List[Dict[str, Any]]) -> int:
        """Add chunks for a document into the vector store."""
        lc_docs = []
        for chunk in chunks:
            metadata = {
                "document_id": document_id,
                "document_name": document_name,
                "page_number": chunk.get("page_number", 1),
                "chunk_index": chunk.get("chunk_index", 0)
            }
            lc_docs.append(LCDocument(
                page_content=chunk["content"],
                metadata=metadata
            ))

        if not lc_docs:
            return 0

        self.vectorstore.add_documents(lc_docs)
        self._save()
        return len(lc_docs)

    def get_total_chunks(self) -> int:
        """Returns the number of indexed document chunks (excluding init placeholder)."""
        try:
            doc_dict = getattr(self.vectorstore.docstore, "_dict", {})
            return sum(1 for doc in doc_dict.values() if not doc.metadata.get("init"))
        except Exception:
            return 0

    def similarity_search_with_score(
        self,
        query: str,
        top_k: int = 4,
        document_ids: Optional[List[int]] = None
    ) -> List[Tuple[LCDocument, float]]:
        """
        Retrieves top-k documents with similarity scores.
        Filters by document_ids if provided.
        """
        try:
            total_chunks = len(getattr(self.vectorstore.docstore, "_dict", {}))
            fetch_count = max(50, total_chunks)

            # Metadata filter callable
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
                fetch_k=fetch_count
            )

            # Convert L2 distance to similarity score (lower distance = higher similarity)
            formatted_results = []
            for doc, score in results:
                similarity = max(0.0, min(1.0, 1.0 / (1.0 + score)))
                formatted_results.append((doc, round(similarity, 4)))

            return formatted_results[:top_k]

        except Exception as e:
            print(f"Error in vector search: {e}")
            return []

    def get_fallback_chunks(
        self,
        document_ids: Optional[List[int]] = None,
        limit: int = 5
    ) -> List[Tuple[LCDocument, float]]:
        """
        Retrieves initial document chunks for specified document_ids (or all docs).
        Used when similarity search yields no results for high-level summary/findings queries.
        """
        try:
            doc_dict = getattr(self.vectorstore.docstore, "_dict", {})
            matched = []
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
            faiss_dir = os.path.join(self.persist_directory, "faiss")
            if not os.path.exists(os.path.join(faiss_dir, "index.faiss")):
                return

            all_docs = self.vectorstore.docstore._dict
            remaining_docs = []
            for doc_id, doc in all_docs.items():
                if doc.metadata.get("document_id") != document_id and not doc.metadata.get("init"):
                    remaining_docs.append(doc)

            placeholder = [LCDocument(page_content="initialization placeholder", metadata={"init": True})]
            docs_to_index = remaining_docs if remaining_docs else placeholder
            self._vectorstore = FAISS.from_documents(docs_to_index, embedding_service.embeddings)
            self._save()

        except Exception as e:
            print(f"Delete vector error: {e}")

    def reindex_all_documents(self, db) -> Dict[str, Any]:
        """
        Re-indexes all existing documents from the database and file system into FAISS.
        """
        from app.models.document import Document
        from app.services.doc_processor import doc_processor

        docs = db.query(Document).all()
        reindexed_count = 0
        total_chunks = 0
        errors = []

        print(f"VectorStoreService: Starting re-indexing for {len(docs)} document records...")

        for doc in docs:
            # Resolve disk file path
            file_path = Path(doc.file_path)
            if not file_path.is_absolute():
                file_path = settings.BASE_DIR / doc.file_path

            if not file_path.exists():
                # Try relative to backend dir or uploads dir
                alt_path = settings.UPLOAD_DIR / Path(doc.file_path).name
                if alt_path.exists():
                    file_path = alt_path
                else:
                    errors.append(f"File not found on disk for doc id={doc.id} ({doc.original_filename})")
                    continue

            try:
                raw_text, chunks = doc_processor.process_file(str(file_path), doc.file_type)
                if chunks:
                    self.add_document_chunks(
                        document_id=doc.id,
                        document_name=doc.original_filename,
                        chunks=chunks
                    )
                    doc.chunk_count = len(chunks)
                    doc.status = "processed"
                    reindexed_count += 1
                    total_chunks += len(chunks)
                    print(f"VectorStoreService: Indexed doc id={doc.id} '{doc.original_filename}' ({len(chunks)} chunks)")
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
            "errors": errors
        }


vectorstore_service = VectorStoreService()
