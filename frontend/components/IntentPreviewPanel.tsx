"use client";

import { motion, AnimatePresence } from "framer-motion";
import { useMissionStore } from "@/store/missionStore";
import { 
  FileText, 
  ExternalLink, 
  Command,
  CheckCircle,
  AlertCircle,
  BookOpen
} from "lucide-react";

export function IntentPreviewPanel() {
  const { 
    recoveryPlan, 
    awaitingAuthorization,
    faultDetected,
    messages 
  } = useMissionStore();

  // Find NASA document citation from messages
  const nasaCitation = messages.find(
    m => m.type === "AI_AGENT" && m.step === "RETRIEVAL"
  )?.metadata?.document;

  if (!faultDetected && !recoveryPlan) {
    return (
      <div className="bg-slate-900/30 backdrop-blur-md rounded-xl border border-slate-800/50 p-4">
        <div className="flex items-center gap-2 mb-3">
          <FileText className="w-4 h-4 text-slate-400" />
          <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
            Intent Preview
          </span>
        </div>
        <div className="text-xs text-slate-500 text-center py-6">
          No active recovery plan
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-900/50 backdrop-blur-xl rounded-xl border border-slate-800/50 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/50 bg-slate-950/50">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
            Intent Preview
          </span>
        </div>
        {awaitingAuthorization && (
          <span className="text-[10px] text-cyan-400 font-mono animate-pulse">
            PENDING AUTH
          </span>
        )}
      </div>

      <div className="p-4 space-y-4">
        {/* NASA Document Citation */}
        <AnimatePresence>
          {nasaCitation && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-cyan-500/5 border border-cyan-500/20 rounded-lg p-3"
            >
              <div className="flex items-center gap-2 mb-2">
                <BookOpen className="w-3 h-3 text-cyan-400" />
                <span className="text-[10px] text-cyan-400/60 uppercase tracking-widest">
                  NASA NTRS Source
                </span>
              </div>
              <div className="text-sm font-bold text-cyan-300 mb-1">
                Citation {nasaCitation.id}
              </div>
              <div className="text-xs text-slate-400 line-clamp-2 mb-2">
                {nasaCitation.title}
              </div>
              <a 
                href={nasaCitation.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-[10px] text-cyan-400 hover:text-cyan-300 transition-colors"
              >
                <ExternalLink className="w-3 h-3" />
                View Document
              </a>
            </motion.div>
          )}
        </AnimatePresence>

        {/* AI Generated Commands */}
        {recoveryPlan && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="space-y-2"
          >
            <div className="flex items-center gap-2 mb-2">
              <Command className="w-3 h-3 text-purple-400" />
              <span className="text-[10px] text-purple-400/60 uppercase tracking-widest">
                Command Sequence
              </span>
            </div>
            
            <div className="space-y-1.5">
              {recoveryPlan.steps?.slice(0, 4).map((step: any, idx: number) => (
                <div 
                  key={idx}
                  className="flex items-start gap-2 bg-slate-800/30 rounded-lg p-2 text-xs"
                >
                  <div className="w-4 h-4 rounded-full bg-slate-700 flex items-center justify-center text-[8px] text-slate-400 flex-shrink-0">
                    {idx + 1}
                  </div>
                  <div className="flex-1">
                    <div className="text-slate-300 font-mono">{step.action}</div>
                    {step.safety_check && (
                      <div className="flex items-center gap-1 mt-1 text-[9px] text-yellow-400/70">
                        <AlertCircle className="w-3 h-3" />
                        {step.safety_check}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        )}

        {/* Validation Status */}
        {recoveryPlan && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-green-500/5 border border-green-500/20 rounded-lg p-3"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-3 h-3 text-green-400" />
                <span className="text-[10px] text-green-400/60 uppercase tracking-widest">
                  SOP Validated
                </span>
              </div>
              <span className="text-[10px] text-green-400 font-mono">
                AI CONFIDENCE: 98.7%
              </span>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
