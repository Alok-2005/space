"use client";

import { useEffect, useState } from "react";
import { useMissionStore } from "@/store/missionStore";
import { 
  Satellite, 
  Wifi, 
  WifiOff, 
  Clock,
  Activity,
  Zap
} from "lucide-react";

function formatDuration(seconds: number): string {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

export function MissionControlHeader() {
  const { 
    connectionStatus, 
    healthScore, 
    faultDetected,
    missionStartTime
  } = useMissionStore();
  
  const [elapsedTime, setElapsedTime] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setElapsedTime(prev => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  const getHealthColor = (score: number) => {
    if (score > 80) return "text-green-400";
    if (score > 50) return "text-yellow-400";
    return "text-red-400";
  };

  return (
    <header className="relative z-10 border-b border-slate-800/50 bg-slate-950/80 backdrop-blur-xl">
      <div className="max-w-[1920px] mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          {/* Logo & Title */}
          <div className="flex items-center gap-4">
            <div className="relative">
              <Satellite className="w-10 h-10 text-cyan-400" />
              <div className="absolute inset-0 bg-cyan-400/20 blur-xl animate-pulse" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-widest bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent uppercase">
                Astrarakshak
              </h1>
              <p className="text-[10px] text-slate-500 tracking-[0.3em] uppercase">
                JIT Autonomous Mission Recovery
              </p>
            </div>
          </div>

          {/* Status Indicators */}
          <div className="flex items-center gap-6">
            {/* Connection Status */}
            <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-800/50 rounded-lg border border-slate-700/50">
              {connectionStatus === "connected" ? (
                <Wifi className="w-4 h-4 text-green-400" />
              ) : (
                <WifiOff className="w-4 h-4 text-red-400" />
              )}
              <span className={`text-[10px] font-bold uppercase ${
                connectionStatus === "connected" ? "text-green-400" : "text-red-400"
              }`}>
                {connectionStatus}
              </span>
            </div>

            {/* Mission Elapsed Time */}
            <div className="px-4 py-2 bg-slate-800/50 rounded-lg border border-slate-700/50">
              <div className="text-[9px] text-slate-500 uppercase tracking-widest mb-1">
                Mission Time
              </div>
              <div className="text-xl font-bold text-cyan-400 font-mono tracking-wider flex items-center gap-2">
                <Clock className="w-4 h-4" />
                T+{formatDuration(elapsedTime)}
              </div>
            </div>

            {/* Health Score */}
            <div className={`px-4 py-2 rounded-lg border ${
              faultDetected 
                ? "bg-red-500/10 border-red-500/30 animate-pulse" 
                : "bg-slate-800/50 border-slate-700/50"
            }`}>
              <div className="text-[9px] text-slate-500 uppercase tracking-widest mb-1">
                System Health
              </div>
              <div className={`text-2xl font-bold font-mono flex items-center gap-2 ${getHealthColor(healthScore)}`}>
                <Activity className="w-4 h-4" />
                {healthScore.toFixed(1)}%
              </div>
            </div>

            {/* Fault Status */}
            <div className={`px-4 py-2 rounded-lg border ${
              faultDetected 
                ? "bg-red-500/20 border-red-500/50" 
                : "bg-green-500/10 border-green-500/30"
            }`}>
              <div className="text-[9px] text-slate-500 uppercase tracking-widest mb-1">
                FDIR Status
              </div>
              <div className={`text-sm font-bold uppercase tracking-wider ${
                faultDetected ? "text-red-400" : "text-green-400"
              }`}>
                {faultDetected ? "⚠ CRISIS ACTIVE" : "MONITORING"}
              </div>
            </div>

            {/* SDA Badge */}
            <div className="px-3 py-2 bg-blue-500/10 border border-blue-500/30 rounded-lg">
              <div className="text-[9px] text-blue-400/60 uppercase tracking-widest">
                SDA Enabled
              </div>
              <div className="flex items-center gap-1 text-xs text-blue-400 font-bold">
                <Zap className="w-3 h-3" />
                <span className="uppercase">Autonomous FDIR</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Top glow line */}
      <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-cyan-500/30 to-transparent" />
    </header>
  );
}
