import React, { useState, useEffect } from 'react';
import { Cpu, Layers, Moon, Sun, Save, RefreshCw, ShieldAlert } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { Toast } from '../components/Toast';
import { api } from '../services/api';

interface SystemSettings {
  llm_provider: string;
  gemini_model: string;
  openai_model: string;
  ollama_model: string;
  ollama_base_url: string;
  chunk_size: number;
  chunk_overlap: number;
  vectorstore_type: string;
}

export const SettingsPage: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);

  // Local form state
  const [provider, setProvider] = useState('gemini');
  const [geminiModel, setGeminiModel] = useState('gemini-3.5-flash-lite');
  const [openaiModel, setOpenaiModel] = useState('gpt-4o-mini');
  const [ollamaModel, setOllamaModel] = useState('llama3');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [chunkSize, setChunkSize] = useState('1000');
  const [chunkOverlap, setChunkOverlap] = useState('150');

  // Load settings from backend on mount
  useEffect(() => {
    const loadSettings = async () => {
      try {
        setLoading(true);
        const res = await api.get<SystemSettings>('/settings');
        const s = res.data;
        setProvider(s.llm_provider);
        setGeminiModel(s.gemini_model);
        setOpenaiModel(s.openai_model);
        setOllamaModel(s.ollama_model);
        setOllamaUrl(s.ollama_base_url);
        setChunkSize(String(s.chunk_size));
        setChunkOverlap(String(s.chunk_overlap));
      } catch (err) {
        console.error('Failed to load settings:', err);
        setToast({ message: 'Failed to load current settings from server', type: 'error' });
      } finally {
        setLoading(false);
      }
    };
    loadSettings();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;
    setSaving(true);
    try {
      await api.post('/settings', {
        llm_provider: provider,
        gemini_model: geminiModel,
        openai_model: openaiModel,
        ollama_model: ollamaModel,
        ollama_base_url: ollamaUrl,
        chunk_size: parseInt(chunkSize, 10),
        chunk_overlap: parseInt(chunkOverlap, 10),
      });
      setToast({ message: 'RAG Pipeline & Model Configuration saved successfully', type: 'success' });
    } catch (err: any) {
      setToast({ message: err.response?.data?.detail || 'Failed to save settings', type: 'error' });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 lg:p-8 max-w-4xl mx-auto space-y-6">
        <div className="animate-pulse space-y-4">
          <div className="h-10 bg-slate-800 rounded-xl w-1/3" />
          <div className="h-48 bg-slate-800 rounded-3xl" />
          <div className="h-32 bg-slate-800 rounded-3xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-white">System Settings & LLM Config</h1>
        <p className="text-slate-400 text-sm mt-1">Configure language models, embedding chunk parameters, and UI themes. Settings are persisted to the database.</p>
      </div>

      {!isAdmin && (
        <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 flex-shrink-0" />
          <span>Read-only view: Admin privileges are required to modify global LLM and chunking settings. Theme preference remains editable.</span>
        </div>
      )}

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}

      <form onSubmit={handleSave} className="space-y-6">
        {/* LLM Provider Selection */}
        <div className="p-6 rounded-3xl glass-panel space-y-4">
          <h3 className="font-bold text-lg text-white flex items-center gap-2">
            <Cpu className="w-5 h-5 text-brand-400" />
            Large Language Model Provider
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {['gemini', 'openai', 'ollama'].map((p) => (
              <button
                type="button"
                key={p}
                disabled={!isAdmin}
                onClick={() => setProvider(p)}
                className={`p-4 rounded-2xl border text-left font-bold capitalize text-sm transition-all disabled:opacity-70 ${
                  provider === p ? 'bg-brand-600/20 border-brand-500 text-white' : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:border-slate-600'
                }`}
              >
                <div className="font-bold">
                  {p === 'gemini' && 'Google Gemini'}
                  {p === 'openai' && 'OpenAI GPT-4o'}
                  {p === 'ollama' && 'Ollama (Local)'}
                </div>
                <div className="text-xs mt-1 font-normal opacity-70">
                  {p === 'gemini' && 'Uses GEMINI_API_KEY from .env'}
                  {p === 'openai' && 'Uses OPENAI_API_KEY from .env'}
                  {p === 'ollama' && 'Local self-hosted LLM'}
                </div>
              </button>
            ))}
          </div>

          {provider === 'gemini' && (
            <div className="space-y-1.5 pt-2">
              <label className="text-xs font-semibold text-slate-300">Gemini Model</label>
              <select
                value={geminiModel}
                disabled={!isAdmin}
                onChange={(e) => setGeminiModel(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              >
                <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite (Recommended)</option>
                <option value="gemini-flash-lite-latest">gemini-flash-lite-latest (Fast)</option>
                <option value="gemini-flash-latest">gemini-flash-latest (Balanced)</option>
                <option value="gemini-3-flash-preview">gemini-3-flash-preview (Preview)</option>
              </select>
            </div>
          )}

          {provider === 'openai' && (
            <div className="space-y-1.5 pt-2">
              <label className="text-xs font-semibold text-slate-300">OpenAI Model</label>
              <select
                value={openaiModel}
                disabled={!isAdmin}
                onChange={(e) => setOpenaiModel(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              >
                <option value="gpt-4o-mini">gpt-4o-mini (Recommended)</option>
                <option value="gpt-4o">gpt-4o (Highest Quality)</option>
                <option value="gpt-3.5-turbo">gpt-3.5-turbo (Fast)</option>
              </select>
            </div>
          )}

          {provider === 'ollama' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Ollama Model Name</label>
                <input
                  type="text"
                  disabled={!isAdmin}
                  value={ollamaModel}
                  onChange={(e) => setOllamaModel(e.target.value)}
                  placeholder="llama3, mistral, etc."
                  className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Ollama Base URL</label>
                <input
                  type="text"
                  disabled={!isAdmin}
                  value={ollamaUrl}
                  onChange={(e) => setOllamaUrl(e.target.value)}
                  placeholder="http://localhost:11434"
                  className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
                />
              </div>
            </div>
          )}
        </div>

        {/* Chunking Config */}
        <div className="p-6 rounded-3xl glass-panel space-y-4">
          <h3 className="font-bold text-lg text-white flex items-center gap-2">
            <Layers className="w-5 h-5 text-purple-400" />
            Document Chunking Parameters
          </h3>
          <p className="text-xs text-slate-400">These settings apply to <strong className="text-slate-300">newly uploaded</strong> documents. Existing indexed documents are not affected until re-indexed.</p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Chunk Size (Characters)</label>
              <input
                type="number"
                disabled={!isAdmin}
                value={chunkSize}
                min={200}
                max={4000}
                onChange={(e) => setChunkSize(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              />
              <p className="text-[10px] text-slate-500">Recommended: 500–1500</p>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Chunk Overlap (Characters)</label>
              <input
                type="number"
                disabled={!isAdmin}
                value={chunkOverlap}
                min={0}
                max={500}
                onChange={(e) => setChunkOverlap(e.target.value)}
                className="w-full px-4 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              />
              <p className="text-[10px] text-slate-500">Recommended: 100–200</p>
            </div>
          </div>
        </div>

        {/* Theme Settings */}
        <div className="p-6 rounded-3xl glass-panel space-y-4">
          <h3 className="font-bold text-lg text-white">Interface Theme Mode</h3>
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-300">Active Theme: <strong className="capitalize text-white">{theme} Mode</strong></span>
            <button
              type="button"
              onClick={toggleTheme}
              className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 flex items-center gap-2"
            >
              {theme === 'dark' ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
              Toggle to {theme === 'dark' ? 'Light' : 'Dark'} Mode
            </button>
          </div>
        </div>

        {isAdmin && (
          <button
            type="submit"
            disabled={saving}
            className="px-6 py-3 rounded-xl glass-button font-bold text-sm flex items-center gap-2 disabled:opacity-60"
          >
            {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            <span>{saving ? 'Saving...' : 'Save Settings'}</span>
          </button>
        )}
      </form>
    </div>
  );
};
