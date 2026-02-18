'use client';

import React from 'react';
import { useMissionStore } from '@/store/missionStore';
import { useConfigStore } from '@/store/configStore';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, ShieldCheck, Download, Search, FileText } from 'lucide-react';

/**
 * High-contrast card showing the specific PDF page citation
 * and the AI-generated command sequence for user approval.
 */
export default function CrisisHUD() {
  const {
    workflow_status,
    nasaCitations,
    activeSOP,
    currentFault,
    executeRecovery,
    abortRecovery
  } = useMissionStore();

  const { ui, mission } = useConfigStore();

  const isCrisis = [
    'diagnosing',
    'searching_ntrs',
    'reading_manual',
    'generating_recovery',
    'awaiting_approval',
    'executing_recovery'
  ].includes(workflow_status);

  if (!isCrisis) return null;

  const activeCitation = nasaCitations && nasaCitations.length > 0 ? nasaCitations[0] : null;

  // Get threat level from fault severity or default
  const threatLevel = currentFault?.severity?.toUpperCase() || 'CRITICAL';
  const threatCode = `LVL_${threatLevel === 'CRITICAL' ? '4' : '3'}_${threatLevel}`;

  return (
    <div className="fixed top-24 right-6 w-[420px] z-[60] pointer-events-none">
      <motion.div
        initial={{ opacity: 0, x: 50, scale: 0.95 }}
        animate={{ opacity: 1, x: 0, scale: 1 }}
        exit={{ opacity: 0, x: 50, scale: 0.95 }}
        className="bg-black/80 backdrop-blur-3xl border border-red-500/30 rounded-2xl overflow-hidden shadow-[0_0_80px_rgba(239,68,68,0.15)] pointer-events-auto"
      >
        {/* Threat Header */}
        <div className="bg-red-500/10 px-5 py-4 border-b border-red-500/20">
          <div className="flex items-center justify-between mb-1">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-red-500 animate-pulse" />
              <span className="text-[10px] font-black text-red-500 tracking-[0.4em] uppercase">Anomaly Response Active</span>
            </div>
            <div className="bg-red-500/20 px-2 py-0.5 rounded text-[9px] font-mono font-bold text-red-400">
              {threatCode}
            </div>
          </div>
          <h2 className="text-xl font-bold text-white tracking-tight leading-tight">
            {currentFault?.fault_type || 'SYSTEM INSTABILITY'}
          </h2>
        </div>

        <div className="p-6 space-y-6">
          {/* JIT Discovery Section */}
          <section className="space-y-3">
            <div className="flex items-center justify-between text-[9px] font-bold text-white/30 uppercase tracking-widest">
              <div className="flex items-center gap-2">
                <Search className="w-3 h-3" />
                <span>Discovery: NASA NTRS Search</span>
              </div>
              {activeCitation ? <span className="text-cyan-400">SOURCE_RESOLVED</span> : <span className="animate-pulse">Querying Database...</span>}
            </div>

            <AnimatePresence mode="wait">
              {activeCitation ? (
                <motion.div
                  key="citation"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="bg-cyan-500/5 border border-cyan-500/20 p-4 rounded-xl relative group"
                >
                  <div className="flex gap-4">
                    <div className="w-10 h-10 rounded-lg bg-cyan-500/10 flex items-center justify-center shrink-0">
                      <FileText className="w-5 h-5 text-cyan-400" />
                    </div>
                    <div>
                      <h4 className="text-[11px] font-bold text-white leading-tight mb-1 line-clamp-2">
                        {activeCitation.title}
                      </h4>
                      <p className="text-[9px] text-white/40 font-mono mb-2">ID: {activeCitation.id} | Score: {activeCitation.score?.toFixed(2)}</p>

                      {activeCitation.pdf_url && (
                        <a
                          href={activeCitation.pdf_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 text-[9px] text-cyan-400 font-bold hover:text-cyan-300 transition-colors uppercase tracking-wider"
                        >
                          <Download className="w-3 h-3" /> External PDF Repository
                        </a>
                      )}
                    </div>
                  </div>
                </motion.div>
              ) : (
                <div className="h-20 bg-white/5 border border-white/5 border-dashed rounded-xl flex items-center justify-center">
                  <div className="text-[9px] text-white/20 font-mono animate-pulse uppercase tracking-[0.2em]">Acquiring Mission-Critical SOP...</div>
                </div>
              )}
            </AnimatePresence>
          </section>

          {/* Zero-Storage RAG Section */}
          <section className="space-y-3 flex-1 overflow-hidden flex flex-col">
            <div className="flex items-center justify-between text-[9px] font-bold text-white/30 uppercase tracking-widest">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-3 h-3 text-green-500/60" />
                <span>Memory Extraction: Full SOP Analysis</span>
              </div>
              {activeSOP ? <span className="text-green-400">ANALYSIS_COMPLETE</span> : <span className="animate-pulse">Parsing In-Memory...</span>}
            </div>

            {activeSOP ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="bg-green-500/5 border border-green-500/10 p-4 rounded-xl relative flex-1 overflow-y-auto custom-scrollbar min-h-[150px] max-h-[300px]"
              >
                <div className="text-[10px] text-green-100/90 font-mono leading-relaxed whitespace-pre-wrap border-l-2 border-green-500/30 pl-3">
                  {activeSOP.length > 1500 ? activeSOP.substring(0, 1500) + '...' : activeSOP}
                </div>
              </motion.div>
            ) : (
              <div className="space-y-2 py-2">
                <div className="h-1 bg-white/5 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full bg-cyan-500/40 w-1/3"
                    animate={{ x: ['-100%', '300%'] }}
                    transition={{ repeat: Infinity, duration: 1.5, ease: "linear" }}
                  />
                </div>
                <div className="h-1 bg-white/5 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full bg-cyan-500/40 w-1/2"
                    animate={{ x: ['-100%', '200%'] }}
                    transition={{ repeat: Infinity, duration: 1.2, ease: "linear", delay: 0.3 }}
                  />
                </div>
              </div>
            )}
          </section>

          {/* Execution Controls */}
          <div className="pt-2 flex flex-col gap-3">
            <div className="flex gap-3">
              <button
                onClick={() => executeRecovery("JIT Crisis HUB Authorization")}
                disabled={!activeSOP}
                className={`
                  flex-1 py-4 rounded-xl flex items-center justify-center gap-2 transition-all relative overflow-hidden group
                  ${activeSOP ? 'bg-red-600 hover:bg-red-500 text-white shadow-[0_0_25px_rgba(220,38,38,0.4)]' : 'bg-white/5 text-white/20 cursor-not-allowed'}
                `}
              >
                {activeSOP && (
                  <motion.div
                    className="absolute inset-0 bg-white/20"
                    initial={{ x: '-100%' }}
                    whileHover={{ x: '100%' }}
                    transition={{ duration: 0.5 }}
                  />
                )}
                <ShieldCheck className="w-5 h-5" />
                <span className="text-xs font-black uppercase tracking-[0.2em]">Authorize Surgical Fix</span>
              </button>

              <button
                onClick={abortRecovery}
                className="px-6 py-4 rounded-xl border border-white/10 text-white/60 hover:text-white hover:bg-white/5 transition-all outline-none"
              >
                <span className="text-[10px] font-bold uppercase tracking-widest">Abort</span>
              </button>
            </div>
            <p className="text-[8px] text-center text-white/15 font-mono uppercase tracking-[0.3em]">
              Autonomous Recovery Cycle: {mission?.satellite_id || 'ASTRARAKSHAK'}-SDA
            </p>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
