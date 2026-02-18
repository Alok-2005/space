"use client";

import { motion } from "framer-motion";
import { useMissionStore } from "@/store/missionStore";
import { 
  Wind, 
  Sun, 
  AlertTriangle,
  Activity,
  Zap
} from "lucide-react";

export function SpaceWeatherPanel() {
  const { spaceWeather } = useMissionStore();

  const getKpColor = (kp: number) => {
    if (kp >= 7) return "text-red-500";
    if (kp >= 5) return "text-orange-400";
    if (kp >= 4) return "text-yellow-400";
    return "text-green-400";
  };

  const getAlertBadge = (level: string) => {
    switch (level?.toLowerCase()) {
      case "alert":
        return "bg-red-500/20 text-red-400 border-red-500/30 animate-pulse";
      case "warning":
        return "bg-orange-500/20 text-orange-400 border-orange-500/30";
      case "watch":
        return "bg-yellow-500/20 text-yellow-400 border-yellow-500/30";
      default:
        return "bg-green-500/20 text-green-400 border-green-500/30";
    }
  };

  return (
    <div className="bg-slate-900/30 backdrop-blur-md rounded-xl border border-slate-800/50 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/50">
        <div className="flex items-center gap-2">
          <div className="relative">
            <Sun className="w-4 h-4 text-amber-400" />
            <div className="absolute inset-0 bg-amber-400/20 blur-md animate-pulse" />
          </div>
          <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
            Space Environment
          </span>
        </div>
        <div className={`px-2 py-1 rounded text-[9px] font-bold border uppercase ${getAlertBadge(spaceWeather?.alert_level)}`}>
          {spaceWeather?.alert_level || "CALM"}
        </div>
      </div>

      <div className="p-4 space-y-3">
        {/* Kp Index */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700/30">
            <div className="flex items-center gap-2 mb-2">
              <Activity className="w-3 h-3 text-slate-500" />
              <span className="text-[10px] text-slate-500 uppercase">Kp Index</span>
            </div>
            <div className={`text-2xl font-bold font-mono ${getKpColor(spaceWeather?.kp_index || 0)}`}>
              {(spaceWeather?.kp_index || 0).toFixed(1)}
              <span className="text-xs text-slate-500 ml-1">/ 9.0</span>
            </div>
          </div>

          <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700/30">
            <div className="flex items-center gap-2 mb-2">
              <Wind className="w-3 h-3 text-slate-500" />
              <span className="text-[10px] text-slate-500 uppercase">Solar Wind</span>
            </div>
            <div className="text-2xl font-bold font-mono text-cyan-400">
              {Math.round(spaceWeather?.solar_wind_speed || 400)}
              <span className="text-xs text-slate-500 ml-1">km/s</span>
            </div>
          </div>
        </div>

        {/* Additional Metrics */}
        <div className="grid grid-cols-2 gap-2">
          <div className="bg-slate-800/20 rounded p-2 text-center">
            <div className="text-[9px] text-slate-500 uppercase mb-1">Plasma Density</div>
            <div className="text-sm font-bold text-slate-300 font-mono">
              {(spaceWeather?.solar_wind_density || 5.0).toFixed(2)}
              <span className="text-[9px] text-slate-500 ml-1">p/cm³</span>
            </div>
          </div>
          <div className="bg-slate-800/20 rounded p-2 text-center">
            <div className="text-[9px] text-slate-500 uppercase mb-1">Magnetic Bz</div>
            <div className="text-sm font-bold text-slate-300 font-mono">
              {(spaceWeather?.magnetic_field_bz || 0).toFixed(2)}
              <span className="text-[9px] text-slate-500 ml-1">nT</span>
            </div>
          </div>
        </div>

        {/* Radiation Warning */}
        {spaceWeather?.kp_index > 5 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-red-500/10 border border-red-500/30 rounded-lg p-3"
          >
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400" />
              <span className="text-xs text-red-400 font-bold uppercase">
                Radiation Hazard
              </span>
            </div>
            <div className="text-[10px] text-red-300/70 mt-1">
              Elevated Kp index detected. Radiation-induced fault scenario possible.
            </div>
          </motion.div>
        )}

        {/* Data Source */}
        <div className="text-[9px] text-slate-600 text-center font-mono pt-2 border-t border-slate-800/30">
          SOURCE: NOAA SWPC (Real-time)
        </div>
      </div>
    </div>
  );
}
