import React, { useState, useEffect } from 'react';
import { Shield, Users, FileText, Terminal, Database, RefreshCw, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { User, Document, SystemLog } from '../types';
import { Toast } from '../components/Toast';

export const AdminPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [files, setFiles] = useState<Document[]>([]);
  const [logs, setLogs] = useState<SystemLog[]>([]);
  const [activeTab, setActiveTab] = useState<'users' | 'files' | 'logs' | 'vector'>('users');
  const [vectorType, setVectorType] = useState<'chroma' | 'faiss'>('faiss');
  const [totalChunks, setTotalChunks] = useState<number>(0);
  const [reindexing, setReindexing] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);

  const loadData = async () => {
    try {
      const [uRes, fRes, lRes, vRes] = await Promise.all([
        api.get<User[]>('/admin/users'),
        api.get<Document[]>('/admin/files'),
        api.get<SystemLog[]>('/admin/logs'),
        api.get<{ active_store: 'chroma' | 'faiss'; total_chunks: number }>('/admin/vector-store'),
      ]);
      setUsers(uRes.data);
      setFiles(fRes.data);
      setLogs(lRes.data);
      setVectorType(vRes.data.active_store);
      setTotalChunks(vRes.data.total_chunks);
    } catch (err: any) {
      console.error(err);
      setToast({ message: err.response?.data?.detail || 'Failed to load admin data', type: 'error' });
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleToggleUser = async (userId: number) => {
    try {
      await api.put(`/admin/users/${userId}/toggle-active`);
      setToast({ message: 'User status updated', type: 'success' });
      loadData();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Failed to update user', type: 'error' });
    }
  };

  const handleToggleRole = async (u: User) => {
    const nextRole = u.role === 'admin' ? 'user' : 'admin';
    try {
      await api.put(`/admin/users/${u.id}/role`, { role: nextRole });
      setToast({ message: `Updated ${u.full_name} role to ${nextRole}`, type: 'success' });
      loadData();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Failed to update role', type: 'error' });
    }
  };

  const handleDeleteFile = async (docId: number) => {
    if (!confirm('Delete this document and its vector embeddings?')) return;
    try {
      await api.delete(`/admin/files/${docId}`);
      setToast({ message: 'Document deleted', type: 'info' });
      loadData();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Failed to delete file', type: 'error' });
    }
  };

  const handleSwitchVectorStore = async (storeType: 'chroma' | 'faiss') => {
    try {
      const res = await api.post('/admin/vector-store/switch', { store_type: storeType });
      setVectorType(res.data.active_store);
      setTotalChunks(res.data.total_chunks);
      setToast({ message: res.data.message || `Vector DB switched to ${storeType.toUpperCase()}`, type: 'success' });
      loadData();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Failed to switch vector store', type: 'error' });
    }
  };

  const handleReindexAll = async () => {
    setReindexing(true);
    try {
      const res = await api.post('/documents/reindex');
      setToast({
        message: `Re-indexed ${res.data.indexed_docs} documents (${res.data.total_chunks} chunks)`,
        type: 'success',
      });
      loadData();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Re-indexing failed', type: 'error' });
    } finally {
      setReindexing(false);
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-8">
      <div className="flex items-center gap-3">
        <div className="w-12 h-12 rounded-2xl bg-purple-500/20 text-purple-400 flex items-center justify-center">
          <Shield className="w-6 h-6" />
        </div>
        <div>
          <h1 className="text-3xl font-extrabold text-white">Admin Control Center</h1>
          <p className="text-slate-400 text-sm">System administration, user access, and vector database management.</p>
        </div>
      </div>

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}

      {/* Tabs Header */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('users')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === 'users' ? 'bg-brand-600 text-white shadow-lg' : 'text-slate-400 hover:bg-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>User Accounts ({users.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('files')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === 'files' ? 'bg-brand-600 text-white shadow-lg' : 'text-slate-400 hover:bg-slate-800'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>Global Uploads ({files.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('vector')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === 'vector' ? 'bg-brand-600 text-white shadow-lg' : 'text-slate-400 hover:bg-slate-800'
          }`}
        >
          <Database className="w-4 h-4" />
          <span>Vector DB Config</span>
        </button>

        <button
          onClick={() => setActiveTab('logs')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === 'logs' ? 'bg-brand-600 text-white shadow-lg' : 'text-slate-400 hover:bg-slate-800'
          }`}
        >
          <Terminal className="w-4 h-4" />
          <span>System Audit Logs</span>
        </button>
      </div>

      {/* Tab Contents */}
      {activeTab === 'users' && (
        <div className="bg-slate-900/60 rounded-3xl border border-slate-800/80 overflow-hidden">
          <div className="divide-y divide-slate-800/80">
            {users.length === 0 ? (
              <div className="p-8 text-center text-slate-400 text-sm">No users found.</div>
            ) : (
              users.map((u) => (
                <div key={u.id} className="p-4 flex items-center justify-between hover:bg-slate-800/40 gap-4">
                  <div>
                    <h4 className="font-bold text-sm text-slate-200">{u.full_name}</h4>
                    <p className="text-xs text-slate-400">{u.email} • Role: {u.role}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleToggleRole(u)}
                      className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-purple-500/15 text-purple-300 border border-purple-500/30 hover:bg-purple-500/25"
                    >
                      {u.role === 'admin' ? 'Make User' : 'Make Admin'}
                    </button>
                    <button
                      onClick={() => handleToggleUser(u.id)}
                      className={`px-3 py-1.5 rounded-xl text-xs font-semibold ${
                        u.is_active ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'
                      }`}
                    >
                      {u.is_active ? 'Active' : 'Disabled'}
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {activeTab === 'files' && (
        <div className="bg-slate-900/60 rounded-3xl border border-slate-800/80 overflow-hidden">
          <div className="divide-y divide-slate-800/80">
            {files.length === 0 ? (
              <div className="p-8 text-center text-slate-400 text-sm">No documents have been uploaded yet.</div>
            ) : (
              files.map((f) => (
                <div key={f.id} className="p-4 flex items-center justify-between hover:bg-slate-800/40">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-xl bg-slate-800 text-brand-400 flex items-center justify-center font-bold text-xs uppercase">
                      {f.file_type}
                    </div>
                    <div>
                      <h4 className="font-semibold text-sm text-slate-200">{f.original_filename}</h4>
                      <p className="text-xs text-slate-400">
                        {(f.file_size / (1024 * 1024)).toFixed(2)} MB • {f.chunk_count} chunks
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium border border-emerald-500/20">
                      {f.status || 'Indexed'}
                    </span>
                    <button
                      onClick={() => handleDeleteFile(f.id)}
                      className="p-1.5 rounded-xl bg-red-500/10 hover:bg-red-500/20 text-red-400"
                      title="Delete file"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {activeTab === 'vector' && (
        <div className="p-6 rounded-3xl glass-panel space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h3 className="text-xl font-bold text-white">Switch Vector Database Engine</h3>
              <p className="text-slate-400 text-sm">
                Active Engine: <strong className="text-brand-400 uppercase">{vectorType}</strong> • Indexed Chunks: <strong className="text-white">{totalChunks}</strong>
              </p>
            </div>
            <button
              onClick={handleReindexAll}
              disabled={reindexing}
              className="px-4 py-2 rounded-xl glass-button text-xs font-bold flex items-center gap-2 disabled:opacity-60"
            >
              <RefreshCw className={`w-4 h-4 ${reindexing ? 'animate-spin' : ''}`} />
              <span>{reindexing ? 'Re-indexing...' : 'Re-index All Documents'}</span>
            </button>
          </div>
          <div className="flex flex-col sm:flex-row gap-4">
            <button
              onClick={() => handleSwitchVectorStore('chroma')}
              className={`p-6 rounded-2xl border text-left flex-1 space-y-2 transition-all ${
                vectorType === 'chroma' ? 'bg-brand-600/20 border-brand-500 text-white' : 'bg-slate-950/60 border-slate-800 text-slate-400'
              }`}
            >
              <h4 className="font-bold text-lg">ChromaDB</h4>
              <p className="text-xs">Persistent vector database built for AI applications.</p>
            </button>

            <button
              onClick={() => handleSwitchVectorStore('faiss')}
              className={`p-6 rounded-2xl border text-left flex-1 space-y-2 transition-all ${
                vectorType === 'faiss' ? 'bg-purple-600/20 border-purple-500 text-white' : 'bg-slate-950/60 border-slate-800 text-slate-400'
              }`}
            >
              <h4 className="font-bold text-lg">FAISS (Meta AI)</h4>
              <p className="text-xs">High-performance vector similarity search library.</p>
            </button>
          </div>
        </div>
      )}

      {activeTab === 'logs' && (
        <div className="bg-slate-950 rounded-2xl border border-slate-800 p-4 font-mono text-xs text-slate-300 max-h-96 overflow-y-auto space-y-1">
          {logs.length === 0 ? (
            <div className="text-slate-500 py-4 text-center">No system audit logs recorded yet.</div>
          ) : (
            logs.map((log) => (
              <div key={log.id} className="flex gap-3">
                <span className="text-slate-500">[{new Date(log.created_at).toLocaleTimeString()}]</span>
                <span className={log.level === 'ERROR' ? 'text-red-400' : 'text-brand-400'}>[{log.level}]</span>
                <span className="text-slate-400">[{log.module}]</span>
                <span>{log.message}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};
