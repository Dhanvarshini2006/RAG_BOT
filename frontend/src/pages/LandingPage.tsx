import React from 'react';
import { Link } from 'react-router-dom';
import { FileText, Cpu, Zap, Sparkles, ArrowRight, CheckCircle2 } from 'lucide-react';
import { motion } from 'framer-motion';
import { Navbar } from '../components/Navbar';
import { useAuth } from '../context/AuthContext';

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 overflow-hidden relative">
      <Navbar />
      {/* Dynamic Background Gradients */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[500px] bg-gradient-to-tr from-brand-600/30 via-purple-600/20 to-pink-500/10 blur-[140px] pointer-events-none rounded-full" />
      <div className="absolute bottom-0 right-0 w-[600px] h-[400px] bg-cyan-500/10 blur-[120px] pointer-events-none rounded-full" />

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16 text-center relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-900/80 border border-brand-500/30 text-brand-400 text-xs font-semibold uppercase tracking-wider mb-8 shadow-lg shadow-brand-500/10"
        >
          <Sparkles className="w-4 h-4 text-brand-400" />
          <span>Next-Gen Gemini & LangChain RAG Architecture</span>
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.1 }}
          className="text-4xl sm:text-6xl lg:text-7xl font-extrabold tracking-tight text-white max-w-5xl mx-auto leading-tight"
        >
          Transform Your Documents into{' '}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-400 via-brand-accent to-pink-400">
            Intelligent AI Conversations
          </span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="mt-6 text-lg sm:text-xl text-slate-300 max-w-3xl mx-auto leading-relaxed"
        >
          Upload PDFs, DOCX, TXT, and CSV files. Ask complex questions and get accurate, context-aware answers backed by instant vector search and exact page citations.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
          className="mt-10 flex flex-wrap items-center justify-center gap-4"
        >
          <Link
            to={user ? '/dashboard' : '/signup'}
            className="px-8 py-4 rounded-2xl glass-button text-base font-bold flex items-center gap-3 group"
          >
            <span>{user ? 'Go to Workspace' : 'Start Free Workspace'}</span>
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </Link>
          <Link
            to={user ? '/chat' : '/login'}
            className="px-8 py-4 rounded-2xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-200 font-semibold text-base transition-colors"
          >
            {user ? 'Open AI Chat' : 'Sign In'}
          </Link>
        </motion.div>
      </section>

      {/* Feature Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 relative z-10">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="p-8 rounded-3xl glass-panel hover:border-brand-500/40 transition-all space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-brand-500/20 text-brand-400 flex items-center justify-center">
              <FileText className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white">Multi-Format RAG</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Seamless parsing for PDFs, Microsoft Word DOCX, raw text, and tabular CSV files with automatic chunking and metadata enrichment.
            </p>
          </div>

          <div className="p-8 rounded-3xl glass-panel hover:border-purple-500/40 transition-all space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-purple-500/20 text-purple-400 flex items-center justify-center">
              <Cpu className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white">ChromaDB & FAISS Engines</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Sub-second vector retrieval powered by local `sentence-transformers` embeddings with switchable ChromaDB and FAISS persistence.
            </p>
          </div>

          <div className="p-8 rounded-3xl glass-panel hover:border-pink-500/40 transition-all space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-pink-500/20 text-pink-400 flex items-center justify-center">
              <Zap className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white">Source Citation Integrity</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Every answer highlights exact document snippets, page numbers, and similarity match percentages to eliminate hallucinations.
            </p>
          </div>
        </div>
      </section>

      {/* Target Audience Cards */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-slate-800/80">
        <h2 className="text-3xl font-extrabold text-center text-white mb-12">
          Tailored for Higher Education & Enterprise Workflows
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          {['Students & Researchers', 'Teachers & Staff', 'Corporate Analysts', 'Legal & Compliance'].map((userType, idx) => (
            <div key={idx} className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 text-center space-y-2">
              <CheckCircle2 className="w-6 h-6 text-emerald-400 mx-auto" />
              <h4 className="font-bold text-slate-200 text-base">{userType}</h4>
              <p className="text-slate-400 text-xs">Instant document insights & fast citations.</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
