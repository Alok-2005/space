'use client';

import { motion } from 'framer-motion';
import { Users, Globe, MapPin, AlertTriangle } from 'lucide-react';
import { useConfigStore } from '@/store/configStore';

interface PopulationRiskProps {
  exposure: any | null;
}

export default function PopulationRisk({ exposure }: PopulationRiskProps) {
  const { populationRisk: riskConfig } = useConfigStore();

  // Use dynamic configuration or exposure data
  const footprint = exposure?.footprint 
    ? `${exposure.footprint.toFixed(0).toLocaleString()} km²` 
    : riskConfig 
      ? `${riskConfig.default_footprint_km2.toLocaleString()} km²`
      : '12,547 km²';
      
  const density = exposure?.max_density 
    ? `${exposure.max_density.toFixed(0).toLocaleString()}/km²` 
    : riskConfig
      ? `${riskConfig.default_density.toLocaleString()}/km²`
      : '25,000/km²';

  // Dynamic risk zones from exposure data or empty
  const riskZones = exposure?.risk_zones || [];

  // Get thresholds from config
  const highThreshold = riskConfig?.high_risk_threshold || 20000;
  const mediumThreshold = riskConfig?.medium_risk_threshold || 10000;

  return (
    <div className="bg-black/40 rounded-xl p-4 border border-white/10">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Globe className="w-4 h-4 text-cyan-400" />
          <span className="text-[10px] text-white/60 tracking-widest uppercase">TERRESTRIAL IMPACT ZONE</span>
        </div>
        <div className="text-[8px] text-white/30 font-mono tracking-tighter">
          SOURCE: {riskConfig?.data_source || 'DASYMETRIC MAPPING V2.1'}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-white/5 rounded-lg p-3 border border-white/5">
          <div className="flex items-center gap-1.5 mb-1">
            <MapPin className="w-3 h-3 text-cyan-400" />
            <span className="text-[10px] text-white/40 uppercase">Footprint</span>
          </div>
          <p className="text-sm font-bold font-mono text-white">{footprint}</p>
        </div>
        <div className="bg-white/5 rounded-lg p-3 border border-white/5">
          <div className="flex items-center gap-1.5 mb-1">
            <Users className="w-3 h-3 text-cyan-400" />
            <span className="text-[10px] text-white/40 uppercase">Max Density</span>
          </div>
          <p className="text-sm font-bold font-mono text-white">{density}</p>
        </div>
      </div>

      <div className="space-y-2">
        <div className="text-[9px] text-white/30 font-semibold uppercase tracking-widest mb-1 px-1">
          Active Ground Track Nodes:
        </div>
        <div className="max-h-[120px] overflow-y-auto space-y-2 pr-1 custom-scrollbar">
          {riskZones.map((zone: any, i: number) => {
            const density = zone.density_per_km2 || 0;
            const isHighRisk = density > highThreshold;
            const isMediumRisk = density > mediumThreshold;
            
            return (
              <div 
                key={i} 
                className={`flex items-center justify-between p-2 rounded border ${
                  isHighRisk 
                    ? 'bg-red-500/10 border-red-500/20 text-red-400' 
                    : isMediumRisk 
                      ? 'bg-yellow-500/10 border-yellow-500/20 text-yellow-400' 
                      : 'bg-white/5 border-white/5 text-white/60'
                }`}
              >
                <div className="flex items-center gap-2">
                  <AlertTriangle className={`w-3 h-3 ${isHighRisk ? 'animate-pulse' : ''}`} />
                  <span className="text-xs font-medium truncate max-w-[120px]">{zone.name}</span>
                </div>
                <span className="text-[10px] font-mono font-bold">
                  {density.toLocaleString()} <span className="text-[8px] opacity-40 italic font-normal">/km²</span>
                </span>
              </div>
            );
          })}
          {riskZones.length === 0 && (
            <div className="text-center py-4 text-white/20 text-[10px] italic border border-dashed border-white/10 rounded">
              NO TERRESTRIAL OVERLAP DETECTED
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
