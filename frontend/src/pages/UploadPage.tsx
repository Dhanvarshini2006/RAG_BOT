import React, { useState, useEffect, useRef } from 'react';
import { UploadCloud, FileText, Trash2, Sparkles, CheckCircle2, AlertCircle, File, Eye } from 'lucide-react';
import { api } from '../services/api';
import { Document, DocumentSummaryResponse } from '../types';
import { Toast } from '../components/Toast';

export const UploadPage: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);
  const [selectedSummary, setSelectedSummary] = useState<DocumentSummaryResponse | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchDocuments = async () => {
    try {
      const res = await api.get<Document[]>('/documents');
      setDocuments(res.data);
    } catch (err: any) {
      console.error(err);
      setToast({ message: err.response?.data?.detail || 'Failed to fetch documents', type: 'error' });
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const file = files[0];

    // Validate type
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['pdf', 'docx', 'txt', 'csv'].includes(ext || '')) {
      setToast({ message: 'Invalid file format. Allowed: PDF, DOCX, TXT, CSV', type: 'error' });
      return;
    }

    // Validate size (25MB)
    if (file.size > 25 * 1024 * 1024) {
      setToast({ message: 'File size exceeds 25MB limit', type: 'error' });
      return;
    }

    setUploading(true);
    setUploadProgress(5);

    const formData = new FormData();
    formData.append('file', file);

    try {
      await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            // Upload phase: 5% → 75% (actual HTTP transfer)
            const uploadPct = Math.round((progressEvent.loaded / progressEvent.total) * 70) + 5;
            setUploadProgress(Math.min(uploadPct, 75));
          }
        },
      });
      // Processing phase: 75% → 100% (server-side text extraction + embedding)
      setUploadProgress(90);
      await new Promise((r) => setTimeout(r, 300)); // brief visual pause
      setUploadProgress(100);
      setToast({ message: `Successfully processed and indexed ${file.name}`, type: 'success' });
      fetchDocuments();
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Upload failed', type: 'error' });
    } finally {
      setTimeout(() => {
        setUploading(false);
        setUploadProgress(0);
      }, 700);
    }

  };

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this document and remove its vector embeddings?')) return;
    try {
      await api.delete(`/documents/${id}`);
      setToast({ message: 'Document deleted successfully', type: 'info' });
      fetchDocuments();
    } catch (err) {
      setToast({ message: 'Failed to delete document', type: 'error' });
    }
  };

  const handleViewSummary = async (id: number) => {
    try {
      const res = await api.get<DocumentSummaryResponse>(`/documents/${id}/summary`);
      setSelectedSummary(res.data);
    } catch (err) {
      setToast({ message: 'Failed to fetch summary', type: 'error' });
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-white">Document Ingestion & Parsing</h1>
        <p className="text-slate-400 text-sm mt-1">
          Upload PDF, DOCX, TXT, or CSV files to extract text chunks and index embeddings.
        </p>
      </div>

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}

      {/* Drag & Drop Box */}
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFileUpload(e.dataTransfer.files);
        }}
        onClick={() => fileInputRef.current?.click()}
        className="p-10 rounded-3xl glass-panel border-2 border-dashed border-slate-700/80 hover:border-brand-500/80 cursor-pointer text-center space-y-4 transition-all hover:bg-slate-900/90 group"
      >
        <input
          type="file"
          ref={fileInputRef}
          onChange={(e) => handleFileUpload(e.target.files)}
          accept=".pdf,.docx,.txt,.csv"
          className="hidden"
        />

        <div className="w-16 h-16 rounded-2xl bg-brand-500/20 text-brand-400 flex items-center justify-center mx-auto group-hover:scale-110 transition-transform">
          <UploadCloud className="w-8 h-8" />
        </div>

        <div className="space-y-1">
          <h3 className="text-lg font-bold text-white">Click or Drag & Drop Documents</h3>
          <p className="text-slate-400 text-xs">Supports PDF, DOCX, TXT, CSV up to 25MB each</p>
        </div>

        {uploading && (
          <div className="max-w-md mx-auto space-y-2 pt-4">
            <div className="flex justify-between text-xs text-brand-400 font-semibold">
              <span>
                {uploadProgress < 75
                  ? 'Uploading file...'
                  : uploadProgress < 95
                  ? 'Extracting text & generating vector embeddings...'
                  : 'Finalizing index...'}
              </span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-brand-500 to-brand-accent transition-all duration-300"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}

      </div>

      {/* Uploaded Documents List */}
      <div className="space-y-4">
        <h2 className="text-xl font-bold text-white">Indexed Documents ({documents.length})</h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {documents.map((doc) => (
            <div key={doc.id} className="p-5 rounded-2xl glass-panel space-y-3 relative group">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-slate-800 text-brand-400 font-bold text-xs flex items-center justify-center uppercase">
                    {doc.file_type}
                  </div>
                  <div>
                    <h4 className="font-bold text-sm text-slate-100 truncate max-w-[200px]" title={doc.original_filename}>
                      {doc.original_filename}
                    </h4>
                    <span className="text-xs text-slate-400">
                      {(doc.file_size / (1024 * 1024)).toFixed(2)} MB • {doc.chunk_count} text chunks
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-1">
                  <button
                    onClick={() => handleViewSummary(doc.id)}
                    className="p-2 rounded-xl bg-slate-800/80 hover:bg-brand-500/20 text-slate-300 hover:text-brand-400 transition-colors"
                    title="View Auto Summary"
                  >
                    <Eye className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="p-2 rounded-xl bg-slate-800/80 hover:bg-red-500/20 text-slate-300 hover:text-red-400 transition-colors"
                    title="Delete Document"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {doc.summary && (
                <p className="text-xs text-slate-400 line-clamp-2 bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/60">
                  {doc.summary}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Summary Modal */}
      {selectedSummary && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="font-bold text-lg text-white truncate">{selectedSummary.filename} - Document Insights</h3>
              <button onClick={() => setSelectedSummary(null)} className="text-slate-400 hover:text-white">✕</button>
            </div>
            <div className="space-y-3">
              <div>
                <h5 className="text-xs font-semibold text-brand-400 uppercase tracking-wider mb-1">Executive Summary</h5>
                <p className="text-slate-300 text-sm leading-relaxed whitespace-pre-wrap">{selectedSummary.summary}</p>
              </div>
              {selectedSummary.keywords.length > 0 && (
                <div>
                  <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Key Entities</h5>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedSummary.keywords.map((kw, i) => (
                      <span key={i} className="px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 text-xs font-medium">
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="pt-2 flex justify-end">
              <button
                onClick={() => setSelectedSummary(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
