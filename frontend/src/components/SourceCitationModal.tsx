import React from 'react';
import { X, FileText, CheckCircle, Percent } from 'lucide-react';
import { SourceCitation } from '../types';

interface Props {
  citations: SourceCitation[];
  isOpen: boolean;
  onClose: () => void;
}

export const SourceCitationModal: React.FC<Props> = ({ citations, isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-2xl w-full p-6 shadow-2xl relative max-h-[85vh] flex flex-col">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4 mb-4">
          <div className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-brand-400" />
            <h3 className="font-bold text-lg text-white">Retrieved Document Sources ({citations.length})</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="overflow-y-auto space-y-4 pr-1 flex-1">
          {citations.length === 0 ? (
            <p className="text-slate-400 text-sm">No source citations available for this response.</p>
          ) : (
            citations.map((cit, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl bg-slate-950/60 border border-slate-800/80 space-y-2"
              >
                <div className="flex items-center justify-between text-xs font-semibold text-slate-300">
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-md bg-brand-500/20 text-brand-400 border border-brand-500/30">
                      Source #{idx + 1}
                    </span>
                    <span className="text-slate-100">{cit.document_name}</span>
                    <span className="text-slate-500">| Page {cit.page_number}</span>
                  </div>
                  <div className="flex items-center gap-1 text-emerald-400">
                    <Percent className="w-3.5 h-3.5" />
                    <span>{(cit.similarity_score * 100).toFixed(1)}% match</span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-slate-900 text-slate-300 text-xs font-mono border border-slate-800 leading-relaxed overflow-x-auto whitespace-pre-wrap">
                  {cit.content}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="border-t border-slate-800 pt-4 mt-4 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm rounded-xl transition-colors font-medium"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
