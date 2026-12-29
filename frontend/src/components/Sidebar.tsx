import React, { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, UploadCloud, MessageSquare, BarChart3, Settings, Shield, User, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

interface SidebarProps {
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen = false, onCloseMobile }) => {
  const { user } = useAuth();
  const [activeModelLabel, setActiveModelLabel] = useState('Gemini RAG Active');

  useEffect(() => {
    api
      .get('/settings')
      .then((res) => {
        const s = res.data;
        if (s.llm_provider === 'gemini') setActiveModelLabel(`${s.gemini_model} Active`);
        else if (s.llm_provider === 'openai') setActiveModelLabel(`OpenAI ${s.openai_model}`);
        else if (s.llm_provider === 'ollama') setActiveModelLabel(`Ollama ${s.ollama_model}`);
      })
      .catch(() => {});
  }, []);

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/upload', label: 'Documents', icon: UploadCloud },
    { to: '/chat', label: 'AI Chat RAG', icon: MessageSquare },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/profile', label: 'Profile', icon: User },
    { to: '/settings', label: 'Settings', icon: Settings },
  ];

  if (user?.role === 'admin') {
    navItems.push({ to: '/admin', label: 'Admin Portal', icon: Shield });
  }

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full py-6 px-4">
      <div className="space-y-1">
        <div className="flex items-center justify-between px-3 pb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Navigation
          </span>
          {mobileOpen && onCloseMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              className="md:hidden p-1 rounded-lg text-slate-400 hover:text-white"
              aria-label="Close navigation menu"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onCloseMobile}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-brand-600 to-brand-700 text-white shadow-lg shadow-brand-500/20'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                }`
              }
            >
              <Icon className="w-4 h-4" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="p-4 rounded-2xl bg-gradient-to-br from-brand-900/40 via-slate-900 to-slate-950 border border-brand-500/20 text-xs">
        <div className="font-semibold text-brand-400 mb-1">{activeModelLabel}</div>
        <p className="text-slate-400 leading-relaxed">
          Retrieval Augmented Generation powered by Dense Embeddings & Vector Stores.
        </p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="w-64 bg-slate-900/50 backdrop-blur-xl border-r border-slate-800/80 hidden md:flex flex-col min-h-[calc(100vh-4rem)]">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm" onClick={onCloseMobile} />
          <aside className="relative z-10 w-64 bg-slate-900 border-r border-slate-800 min-h-screen">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  );
};
