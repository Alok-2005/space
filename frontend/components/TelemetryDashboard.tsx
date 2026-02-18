"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { useMissionStore } from "@/store/missionStore";
import { 
  Activity, 
  Zap, 
  Thermometer, 
  Battery,
  TrendingUp,
  TrendingDown,
  Minus
} from "lucide-react";
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  ResponsiveContainer, 
  Tooltip 
} from "recharts";

interface MetricCardProps {
  label: string;
  value: number | undefined;
  unit: string;
  icon: React.ElementType;
  color: string;
  trend?: "up" | "down" | "stable";
}

function MetricCard({ label, value, unit, icon: Icon, color, trend }: MetricCardProps) {
  const TrendIcon = trend === "up" ? TrendingUp : trend === "down" ? TrendingDown : Minus;
  
  return (
    <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700/50 hover:border-slate-600/50 transition-colors">
      <div className="flex items-center justify-between mb-2">
        <Icon className={`w-4 h-4 ${color}`} />
        <TrendIcon className={`w-3 h-3 ${
          trend === "up" ? "text-green-400" : 
          trend === "down" ? "text-red-400" : "text-slate-400"
        }`} />
      </div>
      <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">{label}</div>
      <div className="text-xl font-bold font-mono text-slate-200">
        {value !== undefined ? value.toFixed(2) : "--"}
        <span className="text-xs text-slate-500 ml-1">{unit}</span>
      </div>
    </div>
  );
}

export function TelemetryDashboard() {
  const { telemetry, healthScore } = useMissionStore();
  const [history, setHistory] = useState<any[]>([]);

  // Build telemetry history for charts
  useEffect(() => {
    if (telemetry) {
      setHistory(prev => {
        const newHistory = [...prev, {
          timestamp: new Date().toLocaleTimeString(),
          voltage: telemetry.power_system?.voltage_v,
          soc: telemetry.power_system?.battery_soc_percent,
          temp: telemetry.thermal?.battery_temp_c
        }];
        return newHistory.slice(-20); // Keep last 20 points
      });
    }
  }, [telemetry]);

  return (
    <div className="bg-slate-900/30 backdrop-blur-md rounded-xl border border-slate-800/50 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/50">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-bold text-slate-200 uppercase tracking-widest">
            Telemetry Dashboard
          </span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
          <span className="text-[10px] text-slate-500 font-mono">LIVE</span>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* Metrics Grid */}
        <div className="grid grid-cols-4 gap-3">
          <MetricCard
            label="Bus Voltage"
            value={telemetry?.power_system?.voltage_v}
            unit="V"
            icon={Zap}
            color="text-yellow-400"
          />
          <MetricCard
            label="Battery SOC"
            value={telemetry?.power_system?.battery_soc_percent}
            unit="%"
            icon={Battery}
            color="text-green-400"
          />
          <MetricCard
            label="Temperature"
            value={telemetry?.thermal?.battery_temp_c}
            unit="°C"
            icon={Thermometer}
            color="text-orange-400"
          />
          <MetricCard
            label="Health Score"
            value={healthScore}
            unit="%"
            icon={Activity}
            color="text-cyan-400"
          />
        </div>

        {/* Real-time Charts */}
        {history.length > 0 && (
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-slate-800/20 rounded-lg p-3 border border-slate-700/30">
              <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-2">
                Voltage Trend
              </div>
              <div className="h-24">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={history}>
                    <XAxis dataKey="timestamp" hide />
                    <YAxis domain={['dataMin - 1', 'dataMax + 1']} hide />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'rgba(15, 23, 42, 0.9)',
                        border: '1px solid rgba(51, 65, 85, 0.5)',
                        borderRadius: '6px',
                        fontSize: '10px'
                      }}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="voltage" 
                      stroke="#eab308" 
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-slate-800/20 rounded-lg p-3 border border-slate-700/30">
              <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-2">
                Battery SOC Trend
              </div>
              <div className="h-24">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={history}>
                    <XAxis dataKey="timestamp" hide />
                    <YAxis domain={[0, 100]} hide />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'rgba(15, 23, 42, 0.9)',
                        border: '1px solid rgba(51, 65, 85, 0.5)',
                        borderRadius: '6px',
                        fontSize: '10px'
                      }}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="soc" 
                      stroke="#22c55e" 
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {/* Data Source Info */}
        <div className="text-[9px] text-slate-600 text-center font-mono">
          SOURCE: {telemetry?.data_source || "Waiting for data..."}
        </div>
      </div>
    </div>
  );
}
