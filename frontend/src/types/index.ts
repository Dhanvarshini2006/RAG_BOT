export interface User {
  id: number;
  full_name: string;
  email: string;
  role: 'user' | 'admin';
  is_active: boolean;
  avatar_url?: string;
  created_at: string;
}

export interface DocumentSummaryResponse {
  document_id: number;
  filename: string;
  summary: string;
  keywords: string[];
}

export interface Document {
  id: number;
  filename: string;
  original_filename: string;
  file_type: 'pdf' | 'docx' | 'txt' | 'csv';
  file_size: number;
  chunk_count: number;
  status: string;
  summary?: string;
  keywords?: string;
  created_at: string;
}

export interface SourceCitation {
  document_id: number;
  document_name: string;
  page_number: number;
  chunk_index: number;
  similarity_score: number;
  content: string;
}

export interface ChatMessage {
  id: number;
  session_id: number;
  role: 'user' | 'assistant';
  content: string;
  citations: SourceCitation[];
  created_at: string;
}

export interface ChatSession {
  id: number;
  title: string;
  is_favorite: string;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface DashboardStats {
  total_users: number;
  total_documents: number;
  total_chats: number;
  total_queries: number;
  total_storage_mb: number;
  avg_response_time_ms: number;
  files_by_type: Record<string, number>;
  recent_queries: string[];
}

export interface SystemLog {
  id: number;
  level: string;
  module: string;
  message: string;
  created_at: string;
}

export interface SearchResult {
  query: string;
  documents: {
    id: number;
    filename: string;
    file_type: string;
    summary?: string;
    created_at: string;
  }[];
  chat_messages: {
    message_id: number;
    session_id: number;
    session_title: string;
    role: string;
    snippet: string;
    created_at: string;
  }[];
}
