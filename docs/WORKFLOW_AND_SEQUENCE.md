# Workflow & Sequence Diagrams

## 1. Document Upload & Ingestion Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as React UI
    participant Backend as FastAPI Server
    participant Processor as Doc Processor
    participant Embedder as SentenceTransformers
    participant VectorDB as ChromaDB / FAISS
    participant DB as SQLite DB

    User->>Frontend: Select & Upload PDF/DOCX/CSV/TXT File
    Frontend->>Backend: POST /api/v1/documents/upload (Multipart File)
    Backend->>Backend: Validate file extension & max size (25MB)
    Backend->>Processor: Extract raw text & split into chunks (1000 chars)
    Processor-->>Backend: Return cleaned text chunks + page numbers
    Backend->>Embedder: Generate 384-dim dense vectors for chunks
    Embedder-->>Backend: Vector Embeddings
    Backend->>VectorDB: Store vectors with document_id metadata
    Backend->>DB: Save document metadata & auto-summary
    Backend-->>Frontend: Return DocumentResponse (Indexed status)
    Frontend-->>User: Update Upload Table with green badge
```

## 2. RAG Query Execution Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as React UI
    participant Backend as FastAPI Server
    participant VectorDB as ChromaDB / FAISS
    participant LLM as Google Gemini API

    User->>Frontend: Enter Question ("What is the remote work policy?")
    Frontend->>Backend: POST /api/v1/chat/message {session_id, query}
    Backend->>VectorDB: Similarity Search (query, top_k=4)
    VectorDB-->>Backend: Top 4 Chunks + Page Numbers + Match Scores
    Backend->>Backend: Construct RAG Context Prompt
    Backend->>LLM: Invoke Gemini 1.5 Flash (Prompt + Context + History)
    LLM-->>Backend: Answer text
    Backend->>Backend: Serialize SourceCitations (doc name, page, score, snippet)
    Backend-->>Frontend: ChatMessageResponse (Answer + Citations)
    Frontend-->>User: Render Markdown Answer & Source Citation Cards
```
