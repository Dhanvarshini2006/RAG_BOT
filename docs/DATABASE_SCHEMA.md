# Database Schema & Entity-Relationship (ER) Diagram

## Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ DOCUMENTS : "owns"
    USERS ||--o{ CHAT_SESSIONS : "creates"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    
    USERS {
        int id PK
        string full_name
        string email UK
        string hashed_password
        string role
        boolean is_active
        datetime created_at
    }

    DOCUMENTS {
        int id PK
        string filename
        string original_filename
        string file_path
        string file_type
        int file_size
        int chunk_count
        text summary
        string keywords
        int user_id FK
        datetime created_at
    }

    CHAT_SESSIONS {
        int id PK
        string title
        int user_id FK
        datetime created_at
        datetime updated_at
    }

    CHAT_MESSAGES {
        int id PK
        int session_id FK
        string role
        text content
        text citations_json
        datetime created_at
    }

    SYSTEM_LOGS {
        int id PK
        string level
        string module
        text message
        datetime created_at
    }

    QUERY_ANALYTICS {
        int id PK
        int user_id
        string query_text
        float response_time_ms
        int retrieved_count
        string llm_provider
        datetime created_at
    }
```

## Table Definitions

### 1. `users`
- Stores user credentials, roles (`user` or `admin`), and authentication status.

### 2. `documents`
- Stores metadata for uploaded files (PDF, DOCX, TXT, CSV), file path references, extracted chunk counts, and auto-generated summaries.

### 3. `chat_sessions`
- Groups chat message history into conversations.

### 4. `chat_messages`
- Contains individual user queries and assistant responses along with serialized `citations_json` (document name, page number, similarity score, match text).

### 5. `system_logs` & `query_analytics`
- Tracks audit events, query performance metrics, and latency analytics.
