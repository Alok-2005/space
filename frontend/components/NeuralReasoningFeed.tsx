'use client';

import React, { useEffect, useRef } from 'react';
import { useMissionStore } from '@/store/missionStore';
import { motion, AnimatePresence } from 'framer-motion';

/**
 * High-tech terminal component showing the AI's step-by-step logic
 * Displays JIT discovery progress from NASA NTRS
 */
export default function NeuralReasoningFeed() {
  const reasoningLogs = useMissionStore((state) => state.reasoningLogs);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom of logs
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [reasoningLogs]);

  if (reasoningLogs.length === 0) return (
    <div className="bg-black/40 backdrop-blur-xl border border-white/5 rounded-lg p-4 h-[200px] flex items-center justify-center">
      <div className="text-[10px] text-white/20 font-mono tracking-widest uppercase animate-pulse">
        Reasoning Core Idle
      </div>
    </div>
  );

  return (
    <div className="bg-black/40 backdrop-blur-xl border border-cyan-500/20 rounded-lg p-4 h-[300px] flex flex-col overflow-hidden">
      <div className="flex items-center justify-between mb-3 border-b border-cyan-500/10 pb-2">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse" />
          <h3 className="text-[10px] font-bold text-cyan-400 tracking-[0.2em] uppercase">Autonomous Recovery Reasoning</h3>
        </div>
        <div className="text-[8px] text-cyan-500/40 font-mono underline decoration-cyan-500/10">SDA_KERNEL_7.2</div>
      </div>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto space-y-2 pr-2 custom-scrollbar"
      >
        <AnimatePresence initial={false}>
          {reasoningLogs.map((log, i) => {
            const isAlert = log.includes('Fault') || log.includes('detected') || log.includes('🚨') || log.includes('Anomalous');
            const isNASA = log.includes('NASA') || log.includes('NTRS') || log.includes('SOP') || log.includes('Citation');

            return (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.3 }}
                className="text-[11px] font-mono leading-relaxed"
              >
                <div className="flex gap-2">
                  <span className="text-cyan-500/30 shrink-0 font-bold tracking-tighter">[{i.toString().padStart(2, '0')}]</span>
                  <span className={`
                    ${isAlert ? 'text-red-400 font-bold' : ''}
                    ${isNASA ? 'text-yellow-400' : 'text-white/70'}
                  `}>
                    {log}
                  </span>
                </div>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>

      <AnimatePresence>
        {useMissionStore.getState().activeSOP && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="mt-3 pt-3 border-t border-yellow-500/20 overflow-hidden"
          >
            <div className="bg-yellow-500/5 p-3 rounded-lg border border-yellow-500/20">
              <div className="flex items-center gap-2 mb-2">
                <div className="w-1.5 h-1.5 rounded-full bg-yellow-400 animate-pulse" />
                <span className="text-[9px] font-bold text-yellow-400 tracking-widest uppercase">NASA JIT_SOP Technical Report</span>
              </div>
              <div className="text-[10px] text-white/50 font-mono leading-relaxed line-clamp-3">
                {useMissionStore.getState().activeSOP}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="mt-3 pt-2 border-t border-cyan-500/5 text-[9px] text-cyan-500/30 flex justify-between items-center shrink-0">
        <div className="flex items-center gap-1">
          <span className="w-1 h-1 bg-cyan-500 rounded-full animate-ping" />
          <span>DATA_LINK: ESTABLISHED</span>
        </div>
        <span className="tracking-widest uppercase">Kernel Logic Flux</span>
      </div>

      <style jsx global>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: rgba(0, 0, 0, 0.1);
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(34, 211, 238, 0.2);
          border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(34, 211, 238, 0.4);
        }
      `}</style>
    </div>
  );
}
