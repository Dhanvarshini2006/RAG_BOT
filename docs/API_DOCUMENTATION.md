# REST API Specifications

Base URL: `/api/v1`

## 1. Authentication Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `POST` | `/auth/register` | Register a new user account | No |
| `POST` | `/auth/login` | Authenticate user & return OAuth2 JWT Bearer Token | No |
| `GET` | `/auth/me` | Fetch details of currently logged-in user | Yes |
| `PUT` | `/auth/profile` | Update profile information or password | Yes |

## 2. Document Management Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `POST` | `/documents/upload` | Upload PDF, DOCX, TXT, or CSV file; chunk & index vectors | Yes |
| `GET` | `/documents` | List all documents belonging to current user | Yes |
| `DELETE` | `/documents/{id}` | Delete document file & wipe vector embeddings | Yes |
| `GET` | `/documents/{id}/summary` | Retrieve executive summary and extracted key entities | Yes |

## 3. RAG Chat & Retrieval Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `POST` | `/chat/sessions` | Create a new conversational chat session | Yes |
| `GET` | `/chat/sessions` | List active chat sessions for user | Yes |
| `DELETE` | `/chat/sessions/{id}` | Delete a chat session and its history | Yes |
| `GET` | `/chat/sessions/{id}/messages` | Retrieve message history with citations for session | Yes |
| `POST` | `/chat/message` | Submit query, run vector search, invoke Gemini, return answer + sources | Yes |

## 4. Search & Analytics Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/search?q={query}` | Search across documents and previous chat history | Yes |
| `GET` | `/analytics/dashboard` | Fetch dashboard statistics (file count, speed, storage) | Yes |

## 5. Admin Portal Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/admin/users` | List all user accounts in system | Admin Only |
| `PUT` | `/admin/users/{id}/toggle-active` | Enable/disable user account access | Admin Only |
| `GET` | `/admin/files` | Global list of uploaded documents | Admin Only |
| `GET` | `/admin/logs` | Fetch system audit logs | Admin Only |
| `POST` | `/admin/vector-store/switch` | Switch active vector engine (`chroma` vs `faiss`) | Admin Only |
