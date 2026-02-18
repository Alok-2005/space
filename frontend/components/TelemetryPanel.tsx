'use client';

import { motion } from 'framer-motion';
import { Zap, Thermometer, Battery, Sun, Activity, Radio, Target } from 'lucide-react';
import React, { memo } from 'react';

interface Telemetry {
  voltage: number;
  temperature: number;
  battery_soc: number;
  battery_soh: number;
  current?: number;
  solar_flux?: number;
}

interface TelemetryPanelProps {
  telemetry: Telemetry | null;
}

const TelemetryCard = ({ icon: Icon, label, value, unit, status, color, subtext }: any) => {
  const colorMap: any = {
    accent: 'text-blue-400 border-blue-500/30 bg-blue-500/5',
    info: 'text-cyan-400 border-cyan-500/30 bg-cyan-500/5',
    warning: 'text-amber-400 border-amber-500/30 bg-amber-500/5',
    success: 'text-emerald-400 border-emerald-500/30 bg-emerald-500/5',
    danger: 'text-rose-400 border-rose-500/30 bg-rose-500/5',
  };

  const dotMap: any = {
    accent: 'bg-blue-400',
    info: 'bg-cyan-400',
    warning: 'bg-amber-400',
    success: 'bg-emerald-400',
    danger: 'bg-rose-400',
  };

  const barMap: any = {
    accent: 'bg-blue-500',
    info: 'bg-cyan-500',
    warning: 'bg-amber-500',
    success: 'bg-emerald-500',
    danger: 'bg-rose-500',
  };

  return (
    <div className={`glass-panel p-4 flex flex-col justify-between group overflow-hidden border ${colorMap[color] || colorMap.accent}`}>
      <div className="absolute top-0 right-0 p-2 opacity-[0.03] group-hover:opacity-10 transition-opacity">
        <Icon className="w-12 h-12" />
      </div>

      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Icon className="w-3.5 h-3.5 opacity-70" />
          <span className="text-[10px] font-orbitron font-bold uppercase tracking-wider opacity-60">{label}</span>
        </div>
        <div className={`w-1.5 h-1.5 rounded-full ${status === 'nominal' ? dotMap[color] : 'bg-rose-500 animate-pulse'} shadow-[0_0_8px_currentColor]`} />
      </div>

      <div className="flex items-baseline gap-1.5">
        <span className="text-3xl font-mono font-bold tracking-tighter">{value}</span>
        <span className="text-[10px] font-bold opacity-40">{unit}</span>
      </div>

      <div className="mt-4 flex flex-col gap-1.5">
        <div className="flex items-center justify-between text-[9px] font-mono opacity-50 uppercase tracking-tight">
          <span>{subtext}</span>
          <span>{status === 'nominal' ? '74%' : 'ERR'}</span>
        </div>
        <div className="h-1 w-full bg-white/5 rounded-full overflow-hidden">
          <motion.div
            className={`h-full ${barMap[color] || barMap.accent}`}
            initial={{ width: 0 }}
            animate={{ width: status === 'nominal' ? '74%' : '100%' }}
            transition={{ duration: 1.5, ease: "easeOut" }}
          />
        </div>
      </div>
    </div>
  );
};

const TelemetryPanel = memo(({ telemetry }: TelemetryPanelProps) => {
  if (!telemetry) return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
      {[...Array(6)].map((_, i) => (
        <div key={i} className="glass-panel h-32 animate-pulse opacity-50" />
      ))}
    </div>
  );

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
      <TelemetryCard
        icon={Zap}
        label="Bus Voltage"
        value={telemetry.voltage.toFixed(1)}
        unit="VDC"
        status={telemetry.voltage < 22 ? 'critical' : 'nominal'}
        color={telemetry.voltage < 22 ? 'danger' : 'accent'}
        subtext="EPS-Primary"
      />
      <TelemetryCard
        icon={Activity}
        label="Bus Current"
        value={(telemetry.current || 2.4).toFixed(2)}
        unit="AMP"
        status="nominal"
        color="info"
        subtext="Total-P1"
      />
      <TelemetryCard
        icon={Thermometer}
        label="Core Temp"
        value={telemetry.temperature.toFixed(1)}
        unit="°C"
        status={telemetry.temperature > 45 ? 'warning' : 'nominal'}
        color={telemetry.temperature > 45 ? 'warning' : 'warning'}
        subtext="BCU-Internal"
      />
      <TelemetryCard
        icon={Battery}
        label="Energy (SoC)"
        value={telemetry.battery_soc.toFixed(1)}
        unit="%"
        status={telemetry.battery_soc < 30 ? 'warning' : 'nominal'}
        color={telemetry.battery_soc < 30 ? 'danger' : 'success'}
        subtext="Li-Ion Stack"
      />
      <TelemetryCard
        icon={Sun}
        label="Solar Flux"
        value={(telemetry.solar_flux || 1361).toFixed(0)}
        unit="W/m²"
        status="nominal"
        color="warning"
        subtext="Photo-Voltaic"
      />
      <TelemetryCard
        icon={Target}
        label="Attitude"
        value="0.04"
        unit="DEG"
        status="nominal"
        color="accent"
        subtext="ADCS-Error"
      />
    </div>
  );
});

TelemetryPanel.displayName = 'TelemetryPanel';

export default TelemetryPanel;