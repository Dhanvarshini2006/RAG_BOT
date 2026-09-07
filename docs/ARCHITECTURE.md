# System Architecture - Smart Document RAG Assistant

## High-Level System Architecture

```
+-----------------------------------------------------------------------------------+
|                                  PRESENTATION LAYER                               |
|   React + TypeScript + Vite + Tailwind CSS + Framer Motion + Lucide Icons         |
|   (Dashboard, Chat Interface with Citations, Audio Input/Speech, Admin Portal)    |
+------------------------------------------+----------------------------------------+
                                           | HTTP REST API (JWT Auth)
                                           v
+-----------------------------------------------------------------------------------+
|                                 APPLICATION LAYER                                 |
|                         FastAPI Backend Server (Uvicorn)                          |
|  +--------------------+  +----------------------+  +--------------------------+  |
|  | Document Processor |  | Embedding Service    |  | Vector Store Abstraction |  |
|  | (PyPDF, docx, CSV) |  | (SentenceTransformers|  | (ChromaDB / FAISS Engine)|  |
|  +---------+----------+  +----------+-----------+  +------------+-------------+  |
+------------|------------------------|---------------------------|-----------------+
             |                        |                           |
             v                        v                           v
+-----------------------+  +----------------------+  +------------------------------+
| Local Disk File Store |  | Local Vector Indices |  | SQLite Relational Database   |
| (data/uploads)        |  | (data/vectorstore)   |  | (Users, Chats, System Logs)  |
+-----------------------+  +----------------------+  +------------------------------+
                                      ^
                                      | RAG Prompt & Context Synthesis
                                      v
                           +--------------------------------------+
                           | Google Gemini API / OpenAI / Ollama  |
                           +--------------------------------------+
```

## Component Descriptions

1. **Frontend SaaS Application**: Modern single-page application built with React 18, TypeScript, Tailwind CSS, Framer Motion, and HTML5 Web Speech API for voice interactions.
2. **FastAPI REST Server**: High-speed asynchronous Python web framework providing structured endpoints for document ingestion, user authentication, RAG chat streaming, search, and admin oversight.
3. **Document Processor**: Clean, robust pipeline using `PyPDF`, `python-docx`, and `pandas` to extract raw text, clean non-printable characters, split into 1000-character overlapping chunks, and tag each chunk with metadata.
4. **Embedding Generator**: CPU/GPU optimized local `sentence-transformers/all-MiniLM-L6-v2` embedding engine generating 384-dimensional dense vectors with zero third-party API costs.
5. **Vector Database Abstraction**: Unified adapter supporting both **ChromaDB** and **FAISS**, featuring persistent disk indexing, similarity score normalization, and top-k filtering.
6. **Gemini RAG Engine**: LangChain-powered conversational chain synthesizing retrieved text chunks with customizable system prompts to generate citation-backed answers.
