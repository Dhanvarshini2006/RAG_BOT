import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Send, Bot, User, Trash2, Download, FileText, Sparkles, Filter, Check, Copy, Star, History, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { api } from '../services/api';
import { ChatMessage, ChatSession, Document, SourceCitation } from '../types';
import { SourceCitationModal } from '../components/SourceCitationModal';
import { AudioRecorder, TextToSpeechButton } from '../components/AudioRecorder';
import { Toast } from '../components/Toast';

export const ChatPage: React.FC = () => {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Mobile sidebar state
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false);

  // Available Documents for RAG Filter
  const [availableDocs, setAvailableDocs] = useState<Document[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([]);
  const [showFilterModal, setShowFilterModal] = useState(false);

  // Source Citation Modal State
  const [activeCitations, setActiveCitations] = useState<SourceCitation[]>([]);
  const [isCitationOpen, setIsCitationOpen] = useState(false);

  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [searchParams] = useSearchParams();

  const fetchSessions = async () => {
    try {
      const res = await api.get<ChatSession[]>('/chat/sessions');
      setSessions(res.data);

      const sessQuery = searchParams.get('session');
      if (sessQuery) {
        setActiveSessionId(parseInt(sessQuery, 10));
      } else if (res.data.length > 0 && !activeSessionId) {
        setActiveSessionId(res.data[0].id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const fetchDocs = async () => {
    try {
      const res = await api.get<Document[]>('/documents');
      setAvailableDocs(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchSessions();
    fetchDocs();
  }, []);

  useEffect(() => {
    if (activeSessionId) {
      api
        .get<ChatMessage[]>(`/chat/sessions/${activeSessionId}/messages`)
        .then((res) => setMessages(res.data))
        .catch(() => setToast({ message: 'Failed to load chat history', type: 'error' }));
    }
  }, [activeSessionId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSendMessage = async (customText?: string) => {
    const textToSend = customText || input;
    if (!textToSend.trim() || loading) return;

    setInput('');
    setLoading(true);

    const tempUserMsg: ChatMessage = {
      id: Date.now(),
      session_id: activeSessionId || 0,
      role: 'user',
      content: textToSend,
      citations: [],
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await api.post<ChatMessage>('/chat/message', {
        session_id: activeSessionId,
        message: textToSend,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
      });

      if (!activeSessionId) {
        setActiveSessionId(res.data.session_id);
        fetchSessions();
      }

      setMessages((prev) => [...prev.filter((m) => m.id !== tempUserMsg.id), tempUserMsg, res.data]);
    } catch (err: any) {
      // Roll back optimistic user message and show toast
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
      setInput(textToSend);
      setToast({ message: err.response?.data?.detail || 'Failed to get RAG response', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const createNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setMobileHistoryOpen(false);
  };

  const deleteSessionById = async (sessId: number) => {
    try {
      await api.delete(`/chat/sessions/${sessId}`);
      if (activeSessionId === sessId) {
        setActiveSessionId(null);
        setMessages([]);
      }
      fetchSessions();
      setToast({ message: 'Chat session deleted', type: 'info' });
    } catch {
      setToast({ message: 'Failed to delete session', type: 'error' });
    }
  };

  const toggleFavoriteSession = async (sess: ChatSession, e: React.MouseEvent) => {
    e.stopPropagation();
    const nextFav = sess.is_favorite === 'true' ? 'false' : 'true';
    try {
      await api.patch(`/chat/sessions/${sess.id}`, { is_favorite: nextFav });
      setSessions((prev) => prev.map((s) => (s.id === sess.id ? { ...s, is_favorite: nextFav } : s)));
    } catch {
      setToast({ message: 'Failed to update session', type: 'error' });
    }
  };

  const exportChatAsTXT = () => {
    if (messages.length === 0) {
      setToast({ message: 'No messages to export', type: 'info' });
      return;
    }
    const chatText = messages
      .map((m) => `[${m.role.toUpperCase()}]: ${m.content}`)
      .join('\n\n------------------------\n\n');
    const blob = new Blob([chatText], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `chat-export-session-${activeSessionId || 'new'}.txt`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const copyToClipboard = (text: string, id: number) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const sessionsSidebarContent = (
    <div className="flex flex-col justify-between h-full">
      <div className="p-4 space-y-4">
        <div className="flex items-center gap-2">
          <button
            onClick={createNewChat}
            className="flex-1 py-2.5 rounded-xl glass-button text-sm font-bold flex items-center justify-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>New Chat Session</span>
          </button>
          {mobileHistoryOpen && (
            <button
              onClick={() => setMobileHistoryOpen(false)}
              className="md:hidden p-2 rounded-xl bg-slate-800 text-slate-300"
              aria-label="Close chat history"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <div className="space-y-1">
          <h4 className="px-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">Chat History</h4>
          <div className="max-h-[calc(100vh-16rem)] overflow-y-auto space-y-1 pr-1">
            {sessions.map((sess) => (
              <div
                key={sess.id}
                onClick={() => {
                  setActiveSessionId(sess.id);
                  setMobileHistoryOpen(false);
                }}
                className={`group w-full text-left px-3 py-2.5 rounded-xl text-xs font-medium transition-all flex items-center justify-between gap-2 cursor-pointer ${
                  activeSessionId === sess.id
                    ? 'bg-slate-800 text-brand-400 border border-slate-700/80'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`}
              >
                <span className="truncate flex-1">{sess.title}</span>
                <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100">
                  <button
                    type="button"
                    onClick={(e) => toggleFavoriteSession(sess, e)}
                    className={`p-1 rounded hover:bg-slate-700/60 ${
                      sess.is_favorite === 'true' ? 'text-amber-400' : 'text-slate-500'
                    }`}
                    title="Favorite session"
                  >
                    <Star className="w-3.5 h-3.5" fill={sess.is_favorite === 'true' ? 'currentColor' : 'none'} />
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteSessionById(sess.id);
                    }}
                    className="p-1 rounded text-slate-500 hover:text-red-400 hover:bg-slate-700/60"
                    title="Delete session"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* RAG Document Filter Button */}
      <div className="p-4 border-t border-slate-800">
        <button
          onClick={() => setShowFilterModal(!showFilterModal)}
          className="w-full p-2.5 rounded-xl bg-slate-800/60 hover:bg-slate-800 border border-slate-700/60 text-xs font-semibold text-slate-300 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-brand-400" />
            <span>RAG Scope Filter</span>
          </div>
          <span className="px-2 py-0.5 rounded-full bg-brand-500/20 text-brand-400 text-[10px]">
            {selectedDocIds.length === 0 ? 'All Docs' : `${selectedDocIds.length} Selected`}
          </span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex h-[calc(100vh-4rem)] bg-slate-950 text-slate-100 overflow-hidden relative">
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}

      {/* Desktop Sessions Sidebar */}
      <div className="w-72 bg-slate-900/70 backdrop-blur-md border-r border-slate-800/80 hidden md:flex flex-col">
        {sessionsSidebarContent}
      </div>

      {/* Mobile Sessions Drawer */}
      {mobileHistoryOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={() => setMobileHistoryOpen(false)} />
          <div className="relative z-10 w-72 bg-slate-900 border-r border-slate-800 h-full">
            {sessionsSidebarContent}
          </div>
        </div>
      )}

      {/* Main Chat Interface */}
      <div className="flex-1 flex flex-col justify-between h-full bg-slate-950 relative">
        {/* Top Chat Bar */}
        <div className="px-6 py-3 border-b border-slate-800/80 bg-slate-900/40 backdrop-blur-md flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileHistoryOpen(true)}
              className="md:hidden p-2 rounded-xl bg-slate-800 text-slate-300"
              aria-label="Open chat history"
            >
              <History className="w-4 h-4" />
            </button>
            <Bot className="w-6 h-6 text-brand-400" />
            <div>
              <h3 className="font-bold text-sm text-white">Smart RAG Assistant</h3>
              <p className="text-[11px] text-slate-400">Contextual answers with vector search & exact source citations</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={exportChatAsTXT}
              className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium flex items-center gap-1.5 transition-colors"
              title="Export chat as TXT"
            >
              <Download className="w-4 h-4" />
              <span className="hidden sm:inline">Export TXT</span>
            </button>
            {activeSessionId && (
              <button
                onClick={() => deleteSessionById(activeSessionId)}
                className="p-2 rounded-xl bg-red-500/10 hover:bg-red-500/20 text-red-400 text-xs font-medium border border-red-500/20 transition-colors"
                title="Clear conversation history"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>

        {/* Message Stream Scroll Area */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto space-y-4 text-slate-400">
              <div className="w-14 h-14 rounded-2xl bg-brand-500/10 text-brand-400 flex items-center justify-center border border-brand-500/20">
                <Sparkles className="w-8 h-8" />
              </div>
              <h3 className="text-xl font-bold text-white">Ask Anything from Your Documents</h3>
              <p className="text-sm leading-relaxed">
                SmartRAG will retrieve relevant text chunks from your vector store and generate clear responses using your configured LLM.
              </p>

              <div className="grid grid-cols-1 gap-2 text-xs w-full text-left pt-2">
                {[
                  'What are the main findings in the uploaded document?',
                  'Summarize key policies or requirements mentioned.',
                  'Extract numerical data and statistics from the CSV/PDF.',
                ].map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSendMessage(q)}
                    className="p-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 transition-colors"
                  >
                    "{q}"
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-xl bg-brand-600/30 border border-brand-500/40 text-brand-400 flex items-center justify-center flex-shrink-0">
                    <Bot className="w-5 h-5" />
                  </div>
                )}

                <div
                  className={`max-w-3xl rounded-2xl p-4 space-y-2 ${
                    msg.role === 'user'
                      ? 'bg-gradient-to-r from-brand-600 to-brand-700 text-white shadow-lg shadow-brand-500/10'
                      : 'bg-slate-900/80 border border-slate-800 text-slate-200 shadow-xl'
                  }`}
                >
                  <div className="prose-custom text-sm">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                  </div>

                  {msg.role === 'assistant' && (
                    <div className="flex items-center justify-between border-t border-slate-800/80 pt-2 text-xs">
                      <div className="flex items-center gap-2">
                        {msg.citations && msg.citations.length > 0 && (
                          <button
                            onClick={() => {
                              setActiveCitations(msg.citations);
                              setIsCitationOpen(true);
                            }}
                            className="px-2.5 py-1 rounded-lg bg-brand-500/20 text-brand-400 font-semibold border border-brand-500/30 hover:bg-brand-500/30 transition-colors flex items-center gap-1.5"
                          >
                            <FileText className="w-3.5 h-3.5" />
                            <span>View {msg.citations.length} Sources</span>
                          </button>
                        )}
                        <TextToSpeechButton text={msg.content} />
                      </div>

                      <button
                        onClick={() => copyToClipboard(msg.content, msg.id)}
                        className="p-1 rounded-lg text-slate-400 hover:text-white"
                        title="Copy message text"
                      >
                        {copiedId === msg.id ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                      </button>
                    </div>
                  )}
                </div>

                {msg.role === 'user' && (
                  <div className="w-8 h-8 rounded-xl bg-purple-600/30 border border-purple-500/40 text-purple-400 flex items-center justify-center flex-shrink-0">
                    <User className="w-5 h-5" />
                  </div>
                )}
              </div>
            ))
          )}

          {loading && (
            <div className="flex gap-4 items-center text-slate-400 text-xs animate-pulse">
              <Bot className="w-6 h-6 text-brand-400 animate-spin-slow" />
              <span>Retrieving vectors & generating RAG answer...</span>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <div className="p-4 border-t border-slate-800/80 bg-slate-900/40 backdrop-blur-md">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendMessage();
            }}
            className="flex items-center gap-2 max-w-4xl mx-auto bg-slate-950/80 border border-slate-800 rounded-2xl p-2 focus-within:border-brand-500 transition-colors"
          >
            <AudioRecorder onTranscript={(text) => setInput((prev) => (prev ? `${prev} ${text}` : text))} />

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your uploaded documents..."
              className="flex-1 bg-transparent px-3 text-sm text-slate-200 placeholder-slate-400 focus:outline-none"
            />

            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="p-2.5 rounded-xl glass-button disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      {/* Source Citation Modal */}
      <SourceCitationModal
        citations={activeCitations}
        isOpen={isCitationOpen}
        onClose={() => setIsCitationOpen(false)}
      />

      {/* Document Filter Modal */}
      {showFilterModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="font-bold text-lg text-white">Filter RAG Document Scope</h3>
            <p className="text-xs text-slate-400">Select specific documents to restrict vector search context:</p>

            <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
              {availableDocs.length === 0 ? (
                <p className="text-xs text-slate-400 py-4 text-center">No documents uploaded yet.</p>
              ) : (
                availableDocs.map((doc) => (
                  <label key={doc.id} className="flex items-center gap-3 p-2.5 rounded-xl bg-slate-950 border border-slate-800 cursor-pointer text-xs">
                    <input
                      type="checkbox"
                      checked={selectedDocIds.includes(doc.id)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setSelectedDocIds((prev) => [...prev, doc.id]);
                        } else {
                          setSelectedDocIds((prev) => prev.filter((id) => id !== doc.id));
                        }
                      }}
                      className="rounded border-slate-700 bg-slate-800 text-brand-500 focus:ring-0"
                    />
                    <span className="font-medium text-slate-200 truncate">{doc.original_filename}</span>
                  </label>
                ))
              )}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setSelectedDocIds([])}
                className="px-3 py-1.5 rounded-xl bg-slate-800 text-xs text-slate-300"
              >
                Reset Filter
              </button>
              <button
                onClick={() => setShowFilterModal(false)}
                className="px-4 py-1.5 rounded-xl glass-button text-xs font-bold"
              >
                Apply
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
