import React, { useState, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { FileText, MessageSquare, Database, Zap, UploadCloud, Plus, Search, ArrowUpRight, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { Document, ChatSession, DashboardStats, SearchResult } from '../types';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { Toast } from '../components/Toast';

export const DashboardPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [vectorStoreType, setVectorStoreType] = useState<string>('FAISS');
  const [loading, setLoading] = useState(true);
  const [searchResult, setSearchResult] = useState<SearchResult | null>(null);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);
  
  const [searchParams] = useSearchParams();
  const queryParam = searchParams.get('search');

  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        setLoading(true);
        const [statsRes, docsRes, sessRes, settingsRes] = await Promise.all([
          api.get<DashboardStats>('/analytics/dashboard'),
          api.get<Document[]>('/documents'),
          api.get<ChatSession[]>('/chat/sessions'),
          api.get('/settings').catch(() => null),
        ]);

        setStats(statsRes.data);
        setDocuments(docsRes.data);
        setSessions(sessRes.data);
        if (settingsRes?.data?.vectorstore_type) {
          setVectorStoreType(String(settingsRes.data.vectorstore_type).toUpperCase());
        }

        if (queryParam) {
          const searchRes = await api.get<SearchResult>(`/search?q=${encodeURIComponent(queryParam)}`);
          setSearchResult(searchRes.data);
        } else {
          setSearchResult(null);
        }
      } catch (err: any) {
        console.error('Failed to load dashboard data:', err);
        setToast({ message: err.response?.data?.detail || 'Failed to load dashboard data', type: 'error' });
      } finally {
        setLoading(false);
      }
    };

    loadDashboardData();
  }, [queryParam]);

  if (loading) {
    return (
      <div className="p-8 space-y-6">
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 space-y-8 max-w-7xl mx-auto">
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-3xl bg-gradient-to-r from-slate-900 via-brand-950/40 to-slate-900 border border-slate-800 shadow-xl relative overflow-hidden">
        <div className="space-y-1 relative z-10">
          <div className="flex items-center gap-2 text-brand-400 font-semibold text-xs uppercase tracking-wider">
            <Sparkles className="w-4 h-4" />
            <span>AI Knowledge Base Ready</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white">Smart Document Workspace</h1>
          <p className="text-slate-400 text-sm">
            Retrieve facts, generate answers with Gemini, and trace citations back to source files.
          </p>
        </div>

        <div className="flex items-center gap-3 relative z-10">
          <Link
            to="/upload"
            className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-sm font-semibold flex items-center gap-2 transition-colors"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload File</span>
          </Link>
          <Link
            to="/chat"
            className="px-4 py-2.5 rounded-xl glass-button text-sm font-semibold flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            <span>New RAG Chat</span>
          </Link>
        </div>
      </div>

      {/* Global Search Results if Query is active */}
      {searchResult && (
        <div className="p-6 rounded-3xl bg-slate-900 border border-brand-500/30 space-y-4">
          <h2 className="font-bold text-lg text-brand-400 flex items-center gap-2">
            <Search className="w-5 h-5" />
            Search Results for "{searchResult.query}"
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="font-semibold text-xs text-slate-400 uppercase mb-2">Matching Documents</h4>
              {searchResult.documents.length === 0 ? (
                <p className="text-xs text-slate-500">No matching documents</p>
              ) : (
                searchResult.documents.map((d) => (
                  <div key={d.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs mb-2">
                    <span className="font-bold text-slate-200">{d.filename}</span>
                    <p className="text-slate-400 truncate">{d.summary}</p>
                  </div>
                ))
              )}
            </div>
            <div>
              <h4 className="font-semibold text-xs text-slate-400 uppercase mb-2">Matching Messages</h4>
              {searchResult.chat_messages.length === 0 ? (
                <p className="text-xs text-slate-500">No matching chat messages</p>
              ) : (
                searchResult.chat_messages.map((m) => (
                  <Link key={m.message_id} to={`/chat?session=${m.session_id}`} className="block p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs mb-2 hover:border-brand-500/50">
                    <span className="font-bold text-brand-400">{m.session_title}</span>
                    <p className="text-slate-300 truncate">{m.snippet}</p>
                  </Link>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Animated Metrics Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="p-6 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Documents</span>
            <FileText className="w-5 h-5 text-brand-400" />
          </div>
          <div className="text-3xl font-extrabold text-white">{stats?.total_documents || 0}</div>
          <div className="text-xs text-slate-400">Indexed & chunked in {vectorStoreType}</div>
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Active Conversations</span>
            <MessageSquare className="w-5 h-5 text-purple-400" />
          </div>
          <div className="text-3xl font-extrabold text-white">{stats?.total_chats || 0}</div>
          <div className="text-xs text-slate-400">{stats?.total_queries || 0} total queries answered</div>
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Storage Consumed</span>
            <Database className="w-5 h-5 text-emerald-400" />
          </div>
          <div className="text-3xl font-extrabold text-white">{stats?.total_storage_mb || 0} MB</div>
          <div className="text-xs text-slate-400">PDFs, DOCX, CSV, TXT</div>
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Avg Latency</span>
            <Zap className="w-5 h-5 text-amber-400" />
          </div>
          <div className="text-3xl font-extrabold text-white">{stats?.avg_response_time_ms || 0} ms</div>
          <div className="text-xs text-slate-400">Vector search + Gemini RAG</div>
        </div>
      </div>

      {/* Main Grid: Recent Documents & Recent Chat History */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Recent Documents Table (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-lg text-white">Recent Uploaded Documents</h3>
            <Link to="/upload" className="text-xs font-semibold text-brand-400 hover:underline flex items-center gap-1">
              <span>View All</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="bg-slate-900/60 rounded-2xl border border-slate-800/80 overflow-hidden">
            {documents.length === 0 ? (
              <div className="p-8 text-center space-y-3">
                <FileText className="w-10 h-10 text-slate-600 mx-auto" />
                <p className="text-slate-400 text-sm">No documents uploaded yet.</p>
                <Link to="/upload" className="inline-block px-4 py-2 bg-brand-600 text-white rounded-xl text-xs font-semibold">
                  Upload First File
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-slate-800/80">
                {documents.slice(0, 5).map((doc) => (
                  <div key={doc.id} className="p-4 flex items-center justify-between hover:bg-slate-800/40 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-xl bg-slate-800 text-brand-400 flex items-center justify-center font-bold text-xs uppercase">
                        {doc.file_type}
                      </div>
                      <div>
                        <h4 className="font-semibold text-sm text-slate-200">{doc.original_filename}</h4>
                        <span className="text-xs text-slate-400">
                          {doc.chunk_count} chunks • {(doc.file_size / 1024).toFixed(1)} KB
                        </span>
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium border border-emerald-500/20">
                      Indexed
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Chat History Quick Access (1 col) */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-lg text-white">Recent Chats</h3>
            <Link to="/chat" className="text-xs font-semibold text-brand-400 hover:underline">
              Open Chat
            </Link>
          </div>

          <div className="space-y-3">
            {sessions.length === 0 ? (
              <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 text-center text-slate-400 text-xs">
                No active conversations. Start asking questions!
              </div>
            ) : (
              sessions.slice(0, 5).map((sess) => (
                <Link
                  key={sess.id}
                  to={`/chat?session=${sess.id}`}
                  className="p-4 rounded-2xl bg-slate-900/60 hover:bg-slate-800/60 border border-slate-800/80 block space-y-1 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <h4 className="font-semibold text-sm text-slate-200 truncate">{sess.title}</h4>
                    <span className="text-[10px] text-slate-400">{sess.message_count || 0} msgs</span>
                  </div>
                  <p className="text-xs text-slate-400">
                    Updated {new Date(sess.updated_at).toLocaleDateString()}
                  </p>
                </Link>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
