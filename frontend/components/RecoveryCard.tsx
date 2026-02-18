'use client';

import { motion } from 'framer-motion';
import { AlertTriangle, Shield, Clock, Users, CheckCircle, XCircle, ChevronRight } from 'lucide-react';

interface RecoveryCardProps {
  fault: string | null;
  script: any | null;
  onApprove: () => void;
  onReject: () => void;
}

export default function RecoveryCard({ fault, script, onApprove, onReject }: RecoveryCardProps) {
  const steps = script?.steps ? script.steps.map((s: any) => s.action) : [
    'Disable non-essential subsystems',
    'Enter power-safe mode (20% duty cycle)',
    'Verify system stability',
    'Gradual restoration of services'
  ];

  const duration = script?.estimated_duration ? `~${Math.round(script.estimated_duration / 60)} min` : '~5 min';
  const population = script?.population_at_risk ? `${script.population_at_risk.toLocaleString()} people` : '~850,000 people';
  const confidence = "94.2%"; // Static for demo AI styling

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="glass-panel rounded-2xl p-6 border border-warning/50 glow-red"
    >
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 bg-warning/20 rounded-lg">
          <AlertTriangle className="w-6 h-6 text-warning" />
        </div>
        <div>
          <h3 className="text-lg font-bold text-warning">Proposed Surgical Fix</h3>
          <p className="text-xs text-gray-400">Autonomous FDIR Generated Recovery</p>
        </div>
      </div>

      <div className="space-y-3 mb-4">
        <div className="bg-panel/50 rounded-lg p-3">
          <p className="text-xs text-gray-400 mb-1">Detected Fault</p>
          <p className="text-sm font-semibold text-white">{fault?.replace('_', ' ') || 'Unknown Anomaly'}</p>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="bg-panel/50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Shield className="w-3 h-3 text-accent" />
              <span className="text-xs text-gray-400">Confidence</span>
            </div>
            <p className="text-lg font-bold text-accent">{confidence}</p>
          </div>
          <div className="bg-panel/50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Clock className="w-3 h-3 text-accent" />
              <span className="text-xs text-gray-400">Duration</span>
            </div>
            <p className="text-lg font-bold text-white">{duration}</p>
          </div>
        </div>

        <div className="bg-danger/10 border border-danger/30 rounded-lg p-3">
          <div className="flex items-center gap-2 mb-2">
            <Users className="w-4 h-4 text-danger" />
            <span className="text-sm font-semibold text-danger">Population at Risk</span>
          </div>
          <p className="text-2xl font-bold text-danger">{population}</p>
          <p className="text-xs text-gray-400 mt-1">Based on ground track footprint analysis</p>
        </div>
      </div>

      <div className="space-y-2">
        <p className="text-xs text-gray-400 font-semibold uppercase">Recovery Steps:</p>
        <div className="space-y-1">
          {steps.map((step: string, i: number) => (
            <div key={i} className="flex items-center gap-2 text-sm text-gray-300">
              <ChevronRight className="w-3 h-3 text-accent" />
              {step}
            </div>
          ))}
        </div>
      </div>

      <div className="mt-4 pt-4 border-t border-panel-border flex gap-3">
        <button
          onClick={onReject}
          className="flex-1 py-2 px-4 bg-danger/20 text-danger border border-danger/50 rounded-lg hover:bg-danger/30 transition-colors text-sm font-medium flex items-center justify-center gap-2"
        >
          <XCircle className="w-4 h-4" />
          REJECT
        </button>
        <button
          onClick={onApprove}
          className="flex-1 py-2 px-4 bg-success/20 text-success border border-success/50 rounded-lg hover:bg-success/30 transition-colors text-sm font-medium flex items-center justify-center gap-2"
        >
          <CheckCircle className="w-4 h-4" />
          AUTHORIZE
        </button>
      </div>
    </motion.div>
  );
}