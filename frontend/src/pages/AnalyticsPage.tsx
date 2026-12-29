import React, { useState, useEffect } from 'react';
import { BarChart3, Zap, PieChart, Activity, Layers } from 'lucide-react';
import { api } from '../services/api';
import { DashboardStats } from '../types';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { Toast } from '../components/Toast';

export const AnalyticsPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);

  useEffect(() => {
    api
      .get<DashboardStats>('/analytics/dashboard')
      .then((res) => setStats(res.data))
      .catch((err) => {
        console.error(err);
        setToast({ message: err.response?.data?.detail || 'Failed to load analytics', type: 'error' });
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-6 lg:p-8 max-w-6xl mx-auto">
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-8">
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
      <div>
        <h1 className="text-3xl font-extrabold text-white">RAG Metrics & System Analytics</h1>
        <p className="text-slate-400 text-sm mt-1">Real-time statistics on document uploads, vector query speeds, and popular topics.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 rounded-2xl glass-panel space-y-2">
          <div className="flex items-center justify-between text-brand-400">
            <span className="text-xs font-semibold uppercase">Total Queries Answered</span>
            <Activity className="w-5 h-5" />
          </div>
          <div className="text-3xl font-bold text-white">{stats?.total_queries || 0}</div>
          <p className="text-xs text-slate-400">Conversational RAG interactions</p>
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-2">
          <div className="flex items-center justify-between text-purple-400">
            <span className="text-xs font-semibold uppercase">Average RAG Latency</span>
            <Zap className="w-5 h-5" />
          </div>
          <div className="text-3xl font-bold text-white">{stats?.avg_response_time_ms || 0} ms</div>
          <p className="text-xs text-slate-400">Vector search + LLM generation</p>
        </div>

        <div className="p-6 rounded-2xl glass-panel space-y-2">
          <div className="flex items-center justify-between text-emerald-400">
            <span className="text-xs font-semibold uppercase">Indexed Documents</span>
            <Layers className="w-5 h-5" />
          </div>
          <div className="text-3xl font-bold text-white">{stats?.total_documents || 0}</div>
          <p className="text-xs text-slate-400">PDF, DOCX, CSV, TXT files</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="p-6 rounded-3xl glass-panel space-y-4">
          <h3 className="font-bold text-lg text-white flex items-center gap-2">
            <PieChart className="w-5 h-5 text-brand-400" />
            Uploaded Documents by Format
          </h3>
          <div className="space-y-3">
            {stats?.files_by_type && Object.keys(stats.files_by_type).length > 0 ? (
              Object.entries(stats.files_by_type).map(([ext, count]) => (
                <div key={ext} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium text-slate-300">
                    <span className="uppercase">{ext}</span>
                    <span>{count} files</span>
                  </div>
                  <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-brand-500 rounded-full"
                      style={{ width: `${Math.min(100, (count / (stats.total_documents || 1)) * 100)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-400">No document breakdown data available.</p>
            )}
          </div>
        </div>

        <div className="p-6 rounded-3xl glass-panel space-y-4">
          <h3 className="font-bold text-lg text-white flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-purple-400" />
            Recent Vector Queries
          </h3>
          <div className="space-y-2">
            {stats?.recent_queries && stats.recent_queries.length > 0 ? (
              stats.recent_queries.map((q, idx) => (
                <div key={idx} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 text-xs text-slate-300 truncate">
                  "{q}"
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-400">No recent queries recorded.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
