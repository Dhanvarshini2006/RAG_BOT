# Smart Document RAG Assistant 🚀

A production-ready, full-stack **Retrieval-Augmented Generation (RAG)** Chatbot SaaS web application built with **FastAPI**, **React + TypeScript + Tailwind CSS**, **LangChain**, **Google Gemini API**, **SentenceTransformers**, and **ChromaDB / FAISS**.

---
     
## Key Features ✨

1. **Multi-Format Ingestion**: Upload PDF, DOCX, TXT, and CSV documents with automatic text cleaning, chunking (1000 chars, 150 overlap), and metadata tagging.
2. **Local Vector Search**: Powered by CPU/GPU optimized `sentence-transformers/all-MiniLM-L6-v2` dense vector embeddings for sub-second semantic retrieval with zero third-party vector search costs.
3. **Switchable Vector Engines**: Configurable persistence with **ChromaDB** and **FAISS**.
4. **Google Gemini LLM Integration**: Generates context-aware answers using Gemini 1.5/2.0 Flash, with fallback support for OpenAI (`gpt-4o-mini`) and local Ollama (`llama3`).
5. **Source Citations**: Every answer displays document name, page number, match percentage score, and exact retrieved text snippets.
6. **Modern SaaS UI**: Glassmorphism dashboard, dark/light mode toggle, chat history sessions, voice input (Speech-to-Text), text-to-speech (TTS), and export to TXT.
7. **Admin & Analytics**: Dashboard metrics, system audit logs, user role management, and global upload management.

---

## Tech Stack 🛠️

- **Backend**: Python 3.10+, FastAPI, Uvicorn, SQLAlchemy, SQLite, PyJWT, Passlib (Bcrypt).
- **AI & RAG**: LangChain, Google Gemini API, SentenceTransformers, ChromaDB, FAISS.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide Icons, React Markdown.
- **Deployment**: Docker, Docker Compose.

---

## Quick Start Guide ⚡

### Prerequisites
- Python 3.10+
- Node.js 18+
- (Optional) Docker & Docker Compose

### 1. Environment Setup

Copy `.env.example` in the backend folder or set your Google Gemini API key:

```bash
cd backend
cp .env.example .env
```

Open `.env` and insert your Gemini API Key:
```env
GEMINI_API_KEY="your-google-gemini-api-key"
```

### 2. Backend Setup & Local Server

```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Backend API will be running at `http://localhost:8000`. API docs available at `http://localhost:8000/docs`.

### 3. Frontend Setup & Development Server

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```
Frontend application will be accessible at `http://localhost:3000`.

---

## Docker Deployment 🐳

Run the entire application stack using Docker Compose:

```bash
docker-compose up --build
```
Access the application at `http://localhost:3000`.

---

## Vercel Deployment ▲

The React + Vite frontend is optimized for **Vercel** with route-level code splitting, vendor chunking, immutable asset caching, security headers, and SPA history rewrites configured in [`vercel.json`](vercel.json) and [`frontend/vercel.json`](frontend/vercel.json).

> **Note on Backend Hosting:** The FastAPI backend uses SQLite, local disk uploads, `sentence-transformers`, FAISS, and ChromaDB, which require persistent storage and exceed Vercel's 250 MB serverless limit. Host `backend/` on a container/Python host (such as Render, Railway, Fly.io, or Cloud Run) and connect it to your Vercel frontend.

1. Deploy `backend/` using [`backend/Dockerfile`](backend/Dockerfile) and set `CORS_ORIGINS` to your Vercel domain (e.g. `https://your-app.vercel.app`).
2. Import this GitHub repository in **Vercel** (either from repo root using `vercel.json`, or by setting **Root Directory** to `frontend`).
3. Add the Vercel Environment Variable:
   ```env
   VITE_API_BASE_URL=https://your-hosted-backend-url.com
   ```
4. Deploy — Vercel builds `frontend/dist` and serves all client-side routes cleanly.

---

## Project Structure 📂

```
smart-document-rag/
├── backend/
│   ├── app/
│   │   ├── api/          # REST Endpoints (auth, documents, chat, search, analytics, admin)
│   │   ├── core/         # Settings, database, security
│   │   ├── models/       # SQLAlchemy DB Models
│   │   ├── schemas/      # Pydantic Schemas
│   │   ├── services/     # DocProcessor, Embeddings, VectorStore, RAG, Analytics
│   │   └── main.py       # FastAPI Entry Point
│   ├── tests/            # Automated pytest unit tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/   # Navbar, Sidebar, Citation Modal, AudioRecorder, Toast, etc.
│   │   ├── context/      # AuthContext, ThemeContext
│   │   ├── pages/        # Dashboard, Upload, Chat, Analytics, Admin, Profile, Settings
│   │   ├── services/     # Axios API Client
│   │   ├── types/        # TypeScript Interfaces
│   │   ├── App.tsx
│   │   └── index.css     # Glassmorphism & Tailwind styles
│   ├── package.json
│   └── Dockerfile
├── docs/                 # Architecture, DB Schema, API Specs, Workflow, Testing Guide
├── sample_documents/     # Sample PDF, CSV, TXT files for RAG testing
├── docker-compose.yml
└── README.md
```

---

## Documentation 📚
- [Architecture Details](docs/ARCHITECTURE.md)
- [Database Schema & ER Diagram](docs/DATABASE_SCHEMA.md)
- [API Specifications](docs/API_DOCUMENTATION.md)
- [Workflow & Sequence Diagrams](docs/WORKFLOW_AND_SEQUENCE.md)
- [Testing Guide](docs/TESTING_GUIDE.md)

---

## License 📜
MIT License - Open Source for education and commercial adaptation.
