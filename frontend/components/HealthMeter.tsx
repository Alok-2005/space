'use client';

import React, { memo } from 'react';
import { motion } from 'framer-motion';
import { Heart, Activity, TrendingUp, TrendingDown } from 'lucide-react';

interface HealthMeterProps {
  score: number;
}

const HealthMeter = memo(({ score }: HealthMeterProps) => {
  const getColor = () => {
    if (score > 80) return 'from-emerald-400 to-cyan-400';
    if (score > 50) return 'from-amber-400 to-orange-500';
    return 'from-rose-500 to-red-700';
  };

  const getStatus = () => {
    if (score > 80) return 'NOMINAL_EXCELLENT';
    if (score > 60) return 'STABLE_GOOD';
    if (score > 40) return 'FAIR_DEGRADED';
    if (score > 20) return 'CRITICAL_POOR';
    return 'IMMEDIATE_FAIL';
  };

  const circumference = 2 * Math.PI * 45;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="glass-panel rounded-2xl p-4 hud-border hud-top-right hud-bottom-left"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-[10px] font-orbitron font-bold uppercase tracking-widest flex items-center gap-2 text-gray-400">
          <Heart className="w-3.5 h-3.5 text-accent" />
          Vitality_Index
        </h3>
        <div className="flex items-center gap-1.5 px-2 py-0.5 bg-accent/10 border border-accent/20 rounded">
          <Activity className="w-3 h-3 text-accent" />
          <span className="text-[8px] font-mono text-accent">PINN_FILTER_ACTIVE</span>
        </div>
      </div>

      <div className="flex items-center justify-center py-1">
        <div className="relative">
          {/* Background circle */}
          <svg className="w-40 h-40 transform -rotate-90">
            <defs>
              <linearGradient id="healthGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#3b82f6" />
                <stop offset="100%" stopColor="#10b981" />
              </linearGradient>
            </defs>
            <circle
              cx="80"
              cy="80"
              r="55"
              stroke="rgba(255,255,255,0.03)"
              strokeWidth="10"
              fill="none"
            />
            {/* Progress circle */}
            <motion.circle
              cx="80"
              cy="80"
              r="55"
              strokeWidth="10"
              fill="none"
              strokeLinecap="round"
              className={`${score > 80 ? 'stroke-success' : score > 50 ? 'stroke-warning' : 'stroke-danger'}`}
              style={{
                strokeDasharray: 2 * Math.PI * 55,
                strokeDashoffset: (2 * Math.PI * 55) - (score / 100) * (2 * Math.PI * 55),
                filter: 'drop-shadow(0 0 8px currentColor)'
              }}
              initial={{ strokeDashoffset: 2 * Math.PI * 55 }}
              animate={{ strokeDashoffset: (2 * Math.PI * 55) - (score / 100) * (2 * Math.PI * 55) }}
              transition={{ duration: 1.5, ease: "easeOut" }}
            />
          </svg>

          {/* Center content */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={`text-4xl font-mono font-black tracking-tighter bg-gradient-to-r ${getColor()} bg-clip-text text-transparent`}>
              {score.toFixed(0)}
            </span>
            <span className="text-[9px] font-orbitron font-bold text-gray-500 mt-0.5 opacity-50">OVERALL_VITAL</span>
          </div>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className={`w-1.5 h-1.5 rounded-full ${score > 80 ? 'bg-success' : score > 50 ? 'bg-warning' : 'bg-danger'} shadow-[0_0_8px_currentColor]`} />
          <span className={`text-[10px] font-orbitron font-bold tracking-wider ${score > 80 ? 'text-success' : score > 50 ? 'text-warning' : 'text-danger'}`}>
            {getStatus()}
          </span>
        </div>
        <div className="flex items-center gap-2 font-mono text-[10px] text-gray-400">
          {score > 50 ? (
            <><TrendingUp className="w-3.5 h-3.5 text-success" /> <span className="opacity-60 uppercase">Stable</span></>
          ) : (
            <><TrendingDown className="w-3.5 h-3.5 text-danger" /> <span className="opacity-60 uppercase">Degrading</span></>
          )}
        </div>
      </div>

      {/* RUL Indicator */}
      <div className="mt-4 pt-3 border-t border-white/5">
        <div className="flex items-center justify-between text-[10px] font-mono">
          <span className="text-gray-500 uppercase tracking-tight">Est. RUL (Prognostics)</span>
          <span className="text-success font-bold text-glow tracking-tighter">8,760.4 HRS</span>
        </div>
      </div>
    </motion.div>
  );
});

export default HealthMeter;