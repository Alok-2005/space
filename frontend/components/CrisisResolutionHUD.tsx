"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useMissionStore } from "@/store/missionStore";
import { Shield, AlertTriangle, Users, Globe, Crosshair } from "lucide-react";

export function CrisisResolutionHUD() {
  const [authorizationReason, setAuthorizationReason] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);
  
  const { 
    faultDetected, 
    currentFault, 
    recoveryPlan, 
    healthScore,
    awaitingAuthorization,
    executeRecovery,
    abortRecovery,
    populationImpact
  } = useMissionStore();

  const handleAuthorize = () => {
    if (!showConfirm) {
      setShowConfirm(true);
    } else {
      executeRecovery(authorizationReason);
      setShowConfirm(false);
      setAuthorizationReason("");
    }
  };

  const handleAbort = () => {
    abortRecovery();
    setShowConfirm(false);
    setAuthorizationReason("");
  };

  if (!faultDetected && !awaitingAuthorization) {
    return (
      <div className="h-full flex flex-col bg-slate-900/30 backdrop-blur-md rounded-xl border border-slate-800/50 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/50">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-green-400" />
            <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
              Crisis Resolution
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 rounded-full bg-green-500" />
            <span className="text-[10px] text-slate-500 font-mono">SYSTEM NOMINAL</span>
          </div>
        </div>
        
        <div className="flex-1 flex flex-col items-center justify-center p-6 text-center">
          <div className="w-20 h-20 rounded-full bg-slate-800/50 flex items-center justify-center mb-4">
            <Shield className="w-10 h-10 text-green-400/50" />
          </div>
          <h3 className="text-sm font-bold text-slate-300 mb-2">All Systems Operational</h3>
          <p className="text-xs text-slate-500">
            Autonomous FDIR monitoring active. Waiting for fault detection.
          </p>
          
          <div className="mt-6 grid grid-cols-2 gap-3 w-full">
            <div className="bg-slate-800/30 rounded-lg p-3">
              <div className="text-[10px] text-slate-500 mb-1">HEALTH SCORE</div>
              <div className={`text-2xl font-bold font-mono ${
                healthScore > 80 ? 'text-green-400' : 
                healthScore > 50 ? 'text-yellow-400' : 'text-red-400'
              }`}>
                {healthScore.toFixed(1)}%
              </div>
            </div>
            <div className="bg-slate-800/30 rounded-lg p-3">
              <div className="text-[10px] text-slate-500 mb-1">FDIR STATUS</div>
              <div className="text-sm font-bold text-green-400">ACTIVE</div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-slate-900/50 backdrop-blur-xl rounded-xl border border-red-500/30 overflow-hidden">
      {/* Alert Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-red-500/10 border-b border-red-500/30">
        <div className="flex items-center gap-2">
          <div className="relative">
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <div className="absolute inset-0 bg-red-400/30 blur-lg animate-pulse" />
          </div>
          <span className="text-xs font-bold text-red-400 uppercase tracking-widest">
            CRISIS DETECTED
          </span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
          <span className="text-[10px] text-red-400 font-mono">ACTION REQUIRED</span>
        </div>
      </div>

      {/* Crisis Details */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Fault Type */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-red-500/10 border border-red-500/30 rounded-lg p-3"
        >
          <div className="text-[10px] text-red-400/60 uppercase tracking-widest mb-1">
            Detected Fault
          </div>
          <div className="text-sm font-bold text-red-300 flex items-center gap-2">
            <Crosshair className="w-4 h-4" />
            {currentFault?.fault_type || "UNKNOWN_ANOMALY"}
          </div>
        </motion.div>

        {/* Population Impact */}
        {populationImpact && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3"
          >
            <div className="text-[10px] text-amber-400/60 uppercase tracking-widest mb-2">
              Population Exposure (PPE)
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="flex items-center gap-1 text-amber-400 mb-1">
                  <Users className="w-3 h-3" />
                  <span className="text-[10px] uppercase">At Risk</span>
                </div>
                <div className="text-xl font-bold text-amber-300 font-mono">
                  {populationImpact.population_protected?.toLocaleString() || "Unknown"}
                </div>
              </div>
              <div>
                <div className="flex items-center gap-1 text-amber-400 mb-1">
                  <Globe className="w-3 h-3" />
                  <span className="text-[10px] uppercase">Coverage</span>
                </div>
                <div className="text-xl font-bold text-amber-300 font-mono">
                  {(populationImpact.coverage_area_km2 / 1000)?.toFixed(1) || "--"}K
                  <span className="text-xs text-amber-400/50 ml-1">km2</span>
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* Recovery Plan Steps */}
        {recoveryPlan && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-slate-800/50 border border-slate-700 rounded-lg p-3"
          >
            <div className="text-[10px] text-slate-500 uppercase tracking-widest mb-2">
              Recovery Plan
            </div>
            <div className="space-y-2">
              {recoveryPlan.steps?.slice(0, 3).map((step: any, idx: number) => (
                <div key={idx} className="flex items-start gap-2 text-xs">
                  <div className="w-5 h-5 rounded-full bg-slate-700 flex items-center justify-center text-[10px] text-slate-400 flex-shrink-0">
                    {idx + 1}
                  </div>
                  <div className="text-slate-300 flex-1">{step.action}</div>
                </div>
              ))}
            </div>
          </motion.div>
        )}

        {/* Authorization Section */}
        {awaitingAuthorization && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-cyan-500/10 border border-cyan-500/30 rounded-lg p-4"
          >
            <div className="text-[10px] text-cyan-400/60 uppercase tracking-widest mb-3">
              Operator Authorization Required
            </div>
            
            {showConfirm ? (
              <div className="space-y-3">
                <textarea
                  value={authorizationReason}
                  onChange={(e) => setAuthorizationReason(e.target.value)}
                  placeholder="Enter authorization code or reason..."
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg p-3 text-xs text-white placeholder-slate-500 focus:border-cyan-500/50 focus:outline-none resize-none"
                  rows={2}
                />
                <div className="flex gap-2">
                  <button
                    onClick={() => setShowConfirm(false)}
                    className="flex-1 py-2 bg-slate-700/50 text-slate-400 rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-slate-700 transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleAuthorize}
                    className="flex-1 py-2 bg-green-500/20 text-green-400 border border-green-500/30 rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-green-500/30 transition-colors"
                  >
                    Confirm
                  </button>
                </div>
              </div>
            ) : (
              <div className="flex gap-2">
                <button
                  onClick={handleAbort}
                  className="flex-1 py-3 bg-red-500/10 text-red-400 border border-red-500/30 rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-red-500/20 transition-colors"
                >
                  Abort
                </button>
                <button
                  onClick={handleAuthorize}
                  className="flex-1 py-3 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-cyan-500/30 transition-colors animate-pulse"
                >
                  Authorize
                </button>
              </div>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}
