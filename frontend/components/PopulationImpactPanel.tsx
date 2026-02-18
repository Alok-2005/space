"use client";

import { motion } from "framer-motion";
import { useMissionStore } from "@/store/missionStore";
import { 
  Users, 
  Globe, 
  MapPin,
  TrendingUp,
  Shield,
  Radio
} from "lucide-react";

export function PopulationImpactPanel() {
  const { populationImpact, faultDetected } = useMissionStore();

  if (!faultDetected || !populationImpact) {
    return (
      <div className="bg-slate-900/30 backdrop-blur-md rounded-xl border border-slate-800/50 p-4">
        <div className="flex items-center gap-2 mb-3">
          <Globe className="w-4 h-4 text-slate-400" />
          <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
            Population Impact
          </span>
        </div>
        <div className="flex flex-col items-center justify-center py-6 text-slate-500">
          <Shield className="w-12 h-12 mb-2 opacity-20" />
          <span className="text-xs">No active crisis</span>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="bg-gradient-to-br from-amber-900/20 to-slate-900/50 backdrop-blur-xl rounded-xl border border-amber-500/30 overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-amber-500/20 bg-amber-500/10">
        <div className="flex items-center gap-2">
          <div className="relative">
            <Users className="w-5 h-5 text-amber-400" />
            <div className="absolute inset-0 bg-amber-400/30 blur-lg animate-pulse" />
          </div>
          <span className="text-xs font-bold text-amber-400 uppercase tracking-widest">
            Proportion of Population Exposure (PPE)
          </span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-amber-500 animate-ping" />
          <span className="text-[10px] text-amber-400 font-mono">CALCULATING</span>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* Main Stats */}
        <div className="grid grid-cols-2 gap-4">
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-slate-800/50 rounded-lg p-4 border border-amber-500/20"
          >
            <div className="flex items-center gap-2 mb-2">
              <Users className="w-4 h-4 text-amber-400" />
              <span className="text-[10px] text-amber-400/60 uppercase tracking-wider">
                Population at Risk
              </span>
            </div>
            <div className="text-3xl font-bold text-amber-300 font-mono">
              {(populationImpact.population_protected || 0).toLocaleString()}
            </div>
            <div className="text-[10px] text-amber-400/50 mt-1">
              People potentially affected
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-slate-800/50 rounded-lg p-4 border border-amber-500/20"
          >
            <div className="flex items-center gap-2 mb-2">
              <MapPin className="w-4 h-4 text-amber-400" />
              <span className="text-[10px] text-amber-400/60 uppercase tracking-wider">
                Coverage Area
              </span>
            </div>
            <div className="text-3xl font-bold text-amber-300 font-mono">
              {((populationImpact.coverage_area_km2 || 0) / 1000).toFixed(1)}K
              <span className="text-sm text-amber-400/50 ml-1">km²</span>
            </div>
            <div className="text-[10px] text-amber-400/50 mt-1">
              Ground footprint affected
            </div>
          </motion.div>
        </div>

        {/* Impact Visualization */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-slate-800/30 rounded-lg p-4 border border-slate-700/30"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-green-400" />
              <span className="text-[10px] text-green-400/60 uppercase tracking-wider">
                Recovery Impact
              </span>
            </div>
            <span className="text-[10px] text-green-400 font-mono">
              POST-RECOVERY ESTIMATE
            </span>
          </div>

          <div className="relative h-16 bg-slate-900/50 rounded-lg overflow-hidden">
            {/* Population bar */}
            <div className="absolute inset-0 flex items-center px-4">
              <div className="flex-1">
                <div className="text-[10px] text-slate-500 mb-1">Population Protection</div>
                <div className="w-full bg-slate-700/50 rounded-full h-2 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: "100%" }}
                    transition={{ duration: 1, delay: 0.5 }}
                    className="h-full bg-gradient-to-r from-green-500 to-emerald-400"
                  />
                </div>
              </div>
              <div className="ml-4 text-right">
                <div className="text-sm font-bold text-green-400 font-mono">100%</div>
                <div className="text-[9px] text-green-400/50">Protected</div>
              </div>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2">
            <div className="text-center">
              <div className="text-lg font-bold text-amber-300 font-mono">
                <Radio className="w-4 h-4 inline mr-1" />
                12
              </div>
              <div className="text-[9px] text-slate-500">Ground Stations</div>
            </div>
            <div className="text-center">
              <div className="text-lg font-bold text-amber-300 font-mono">
                <Globe className="w-4 h-4 inline mr-1" />
                8
              </div>
              <div className="text-[9px] text-slate-500">Countries</div>
            </div>
            <div className="text-center">
              <div className="text-lg font-bold text-amber-300 font-mono">
                <Shield className="w-4 h-4 inline mr-1" />
                24/7
              </div>
              <div className="text-[9px] text-slate-500">Monitoring</div>
            </div>
          </div>
        </motion.div>

        {/* SDA Metrics */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="bg-blue-500/5 border border-blue-500/20 rounded-lg p-3"
        >
          <div className="flex items-center justify-between">
            <div className="text-[10px] text-blue-400/60 uppercase tracking-wider">
              SDA Residual Error Attribution
            </div>
            <div className="text-[10px] text-blue-400 font-mono">
              &lt; 0.001%
            </div>
          </div>
          <div className="text-[9px] text-slate-500 mt-1">
            Autonomous FDIR confidence level
          </div>
        </motion.div>
      </div>
    </motion.div>
  );
}
