'use client';

import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { format } from 'date-fns';
import {
  Activity, AlertTriangle, CheckCircle, XCircle, Satellite, Zap,
  Thermometer, Battery, Wind, Globe, Clock, Play, Square, RefreshCw,
  Radio, Shield, TrendingUp, AlertOctagon, Terminal, Server,
  Crosshair, Signal, ZapOff,
  Database
} from 'lucide-react';
import { useMissionStore } from '@/store/missionStore';
import { useConfigStore } from '@/store/configStore';
import SubsystemHealth from '@/components/SubsystemHealth';
import DiagnosticCore from '@/components/DiagnosticCore';
import PopulationRisk from '@/components/PopulationRisk';
import OrbitalVisualizer from '@/components/OrbitalVisualizer';
import NeuralReasoningFeed from '@/components/NeuralReasoningFeed';
import CrisisHUD from '@/components/CrisisHUD';
import EnhancedTechnicalIntel from '@/components/EnhancedTechnicalIntel';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Format seconds to HH:MM:SS
const formatDuration = (seconds: number): string => {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
};

// Dynamic icon mapping
const iconMap: Record<string, React.ElementType> = {
  Zap, Battery, Thermometer, Wind, Activity, Database, Shield, Globe, Server, Radio
};

export default function MissionControl() {
  const store = useMissionStore();
  const configStore = useConfigStore();
  const [ws, setWs] = useState<WebSocket | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [approvalReason, setApprovalReason] = useState('');
  const [hasShownModal, setHasShownModal] = useState(false);
  const missionStartTime = useRef<Date>(new Date());
  const elapsedInterval = useRef<NodeJS.Timeout | null>(null);

  // Fetch configuration on mount
  useEffect(() => {
    configStore.fetchAllConfig();
  }, []);

  // WebSocket connection
  useEffect(() => {
    const websocket = new WebSocket(`${API_URL.replace('http', 'ws')}/ws/live`);

    websocket.onopen = () => {
      console.log('✅ Connected to ASTRARAKSHAK Command');
      store.setConnected(true);
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.telemetry) store.setTelemetry(data.telemetry);
      if (data.position) store.setSatellitePosition(data.position);
      if (data.health_score !== undefined) store.updateHealthScore(data.health_score);
      if (data.workflow_status) store.setWorkflowStatus(data.workflow_status);
      if (data.fault) store.triggerFault({ fault_type: data.fault });
      if (data.recovery_pending !== undefined) store.setRecoveryPending(data.recovery_pending);
      if (data.space_weather) store.setSpaceWeather(data.space_weather);
      if (data.population_risk) store.setPopulationRisk(data.population_risk);

      // JIT Mission Recovery Data
      if (data.reasoning_logs) store.setReasoningLogs(data.reasoning_logs);
      if (data.active_sop !== undefined) store.setActiveSOP(data.active_sop);
      if (data.nasa_citations) store.setNasaCitations(data.nasa_citations);

      // Active faults from backend
      if (data.active_faults !== undefined) {
        // Update active faults in store
        data.active_faults.forEach((fault: string) => {
          if (!store.active_faults.includes(fault)) {
            store.addActiveFault(fault);
          }
        });
      }

      if (data.messages) {
        data.messages.forEach((msg: any) => store.addMessage(msg));
      }

      if (data.workflow_status === 'awaiting_approval' && !hasShownModal && !showModal) {
        setShowModal(true);
        setHasShownModal(true);
      }

      if (data.workflow_status !== 'awaiting_approval' && hasShownModal) {
        setHasShownModal(false);
        setShowModal(false);
      }
    };

    websocket.onclose = () => {
      console.log('❌ Disconnected from Command');
      store.setConnected(false);
    };

    setWs(websocket);
    return () => websocket.close();
  }, [hasShownModal, showModal]);

  useEffect(() => {
    elapsedInterval.current = setInterval(() => {
      const elapsed = (Date.now() - missionStartTime.current.getTime()) / 1000;
      store.setMissionElapsed(elapsed);
    }, 1000);
    return () => { if (elapsedInterval.current) clearInterval(elapsedInterval.current); };
  }, []);

  const startSimulation = async () => {
    try {
      await axios.post(`${API_URL}/simulation/start`);
      store.setSimulating(true);
    } catch (e) {
      console.error('Failed to start simulation:', e);
    }
  };

  const stopSimulation = async () => {
    try {
      await axios.post(`${API_URL}/simulation/stop`);
      store.setSimulating(false);
    } catch (e) {
      console.error('Failed to stop simulation:', e);
    }
  };

  const injectFault = async (type: string) => {
    try {
      const response = await axios.post(`${API_URL}/fault/inject`, { fault_type: type, params: {} });
      
      // Add fault to active faults list
      store.addActiveFault(type);
      
      // Log success
      console.log(`✅ Fault injected: ${type}`, response.data);
      
      // Show alert for critical faults
      const faultConfig = configStore.getFaultType(type);
      if (faultConfig?.severity === 'critical') {
        store.addMessage({
          agent: 'FAULT_INJECTION',
          type: 'warning',
          content: `CRITICAL FAULT INJECTED: ${faultConfig.name}`,
          timestamp: new Date().toISOString()
        });
      }
    } catch (e: any) {
      console.error('❌ Failed to inject fault:', e);
      store.addMessage({
        agent: 'SYSTEM',
        type: 'error',
        content: `Failed to inject fault: ${e.message}`,
        timestamp: new Date().toISOString()
      });
    }
  };

  const clearFaults = async () => {
    try {
      const response = await axios.post(`${API_URL}/fault/clear`);
      store.clearActiveFaults();
      
      // Clear any current fault in the store
      if (store.currentFault) {
        store.clearFault();
      }
      
      console.log('✅ All faults cleared', response.data);
      
      store.addMessage({
        agent: 'SYSTEM',
        type: 'result',
        content: 'All faults cleared - System returned to normal operation',
        timestamp: new Date().toISOString()
      });
    } catch (e: any) {
      console.error('❌ Failed to clear faults:', e);
      store.addMessage({
        agent: 'SYSTEM',
        type: 'error',
        content: `Failed to clear faults: ${e.message}`,
        timestamp: new Date().toISOString()
      });
    }
  };

  const submitApproval = async (approved: boolean) => {
    try {
      await axios.post(`${API_URL}/recover/approve`, { approved, reason: approvalReason });
      store.setOperatorApproval(approved);
      setShowModal(false);
      setApprovalReason('');
    } catch (e) {
      console.error('Failed to submit approval:', e);
    }
  };

  // Get dynamic configuration
  const missionConfig = configStore.mission;
  const uiConfig = configStore.ui;
  const faultTypes = configStore.faultTypes;
  const isLoading = configStore.isLoading;

  // Dynamic metrics based on configuration
  const getMetrics = () => {
    const telemetry = store.telemetry;
    const metrics = [];
    
    if (telemetry?.voltage !== undefined) {
      metrics.push({
        label: 'BUS VOLTAGE',
        value: telemetry.voltage,
        unit: 'V',
        color: 'text-yellow-400',
        icon: Zap
      });
    }
    
    if (telemetry?.battery_soc !== undefined) {
      metrics.push({
        label: 'BATTERY SOC',
        value: telemetry.battery_soc,
        unit: '%',
        color: 'text-green-400',
        icon: Battery
      });
    }
    
    if (telemetry?.temperature !== undefined) {
      metrics.push({
        label: 'INTERNAL TEMP',
        value: telemetry.temperature,
        unit: '°C',
        color: 'text-orange-400',
        icon: Thermometer
      });
    }
    
    if (telemetry?.solar_flux !== undefined) {
      metrics.push({
        label: 'SOLAR RADIATION',
        value: telemetry.solar_flux,
        unit: 'W/m²',
        color: 'text-amber-400',
        icon: Wind
      });
    }
    
    return metrics;
  };

  // Get health score color based on config
  const getHealthScoreColor = (score: number) => {
    const weights = missionConfig?.health_score_weights;
    if (score > 80) return 'text-green-400';
    if (score > 50) return 'text-yellow-400';
    return 'text-red-500';
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#0a0a0f] text-white flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-cyan-400 tracking-widest">LOADING CONFIGURATION...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0a0a0f] text-white font-mono overflow-hidden">
      <div className="fixed inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-[size:50px_50px] pointer-events-none" />

      {/* Header HUD */}
      <header className="relative z-20 border-b border-white/10 bg-black/40 backdrop-blur-md px-6 py-4">
        <div className="max-w-[1920px] mx-auto flex justify-between items-center">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 bg-cyan-500/20 rounded-lg flex items-center justify-center border border-cyan-500/30">
              <Satellite className="w-6 h-6 text-cyan-400" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-widest bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent uppercase">
                {missionConfig?.name || 'Astrarakshak'}
              </h1>
              <p className="text-xs text-white/40 tracking-[0.3em]">
                {missionConfig?.description || 'AUTONOMOUS SATELLITE OPERATIONS'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2 px-3 py-1.5 bg-white/5 rounded border border-white/10">
              <div className={`w-2 h-2 rounded-full ${store.is_connected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
              <span className="text-xs text-white/60">{store.is_connected ? 'ONLINE' : 'OFFLINE'}</span>
            </div>

            <div className="px-4 py-2 bg-black/60 rounded border border-cyan-500/30">
              <div className="text-[10px] text-cyan-400/60 tracking-widest">MISSION ELAPSED</div>
              <div className="text-xl font-bold text-cyan-400 font-mono tracking-wider">
                T+{formatDuration(store.mission_elapsed || 0)}
              </div>
            </div>

            <div className="px-4 py-2 bg-black/60 rounded border border-white/10">
              <div className="text-[10px] text-white/40 tracking-widest">HEALTH SCORE</div>
              <div className={`text-2xl font-bold font-mono ${getHealthScoreColor(store.healthScore ?? 100)}`}>
                {(store.healthScore ?? 100).toFixed(1)}%
              </div>
            </div>

            <div className={`px-4 py-2 rounded border cursor-pointer transition-all ${store.workflow_status === 'awaiting_approval' || store.awaitingAuthorization
              ? 'bg-red-500/20 border-red-500/50 animate-pulse outline outline-1 outline-red-500/50' : 'bg-black/60 border-white/10'}`}
              onClick={() => (store.workflow_status === 'awaiting_approval' || store.awaitingAuthorization) && setShowModal(true)}>
              <div className="text-[10px] text-white/40 tracking-widest uppercase">System Status</div>
              <div className={`text-sm font-bold uppercase tracking-wider ${store.workflow_status === 'awaiting_approval' || store.awaitingAuthorization ? 'text-red-400' :
                store.workflow_status === 'monitoring' ? 'text-green-400' : 'text-yellow-400'}`}>
                {store.workflow_status.replace('_', ' ')}
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="relative z-10 max-w-[1920px] mx-auto p-6">
        <div className="grid grid-cols-12 gap-6">

          <div className="col-span-8 space-y-6">
            <div className="grid grid-cols-12 gap-6">
              <div className="col-span-8 relative h-[450px] bg-black/40 rounded-xl border border-white/10 overflow-hidden group">
                <div className="absolute top-4 left-4 z-10 flex items-center gap-2">
                  <Globe className="w-4 h-4 text-cyan-400" />
                  <span className="text-xs text-cyan-400/60 tracking-widest">
                    ORBITAL DYNAMICS - {store.satellitePosition?.velocity?.toFixed(2) || '--'} km/s
                  </span>
                </div>

                <div className="w-full h-full">
                  <OrbitalVisualizer />
                </div>

                <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/90 to-transparent p-6 flex justify-between items-end border-t border-white/5">
                  <div className="space-y-1">
                    <div className="text-[10px] text-white/40 tracking-widest uppercase">Geodetic Coordinates</div>
                    <div className="text-xl font-bold font-mono text-cyan-400">
                      {store.satellitePosition ? `${store.satellitePosition.lat.toFixed(4)}°N / ${store.satellitePosition.lon.toFixed(4)}°E` : '-- / --'}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-[10px] text-white/40 tracking-widest uppercase">Altitude</div>
                    <div className="text-xl font-bold font-mono text-cyan-400 tracking-tight">
                      {store.satellitePosition?.alt.toFixed(2) || '--'} <span className="text-xs font-normal opacity-40">KM</span>
                    </div>
                  </div>
                </div>
              </div>

              <div className="col-span-4 space-y-6">
                <DiagnosticCore />
                <SubsystemHealth />
              </div>
            </div>

            {/* Dynamic Metrics Grid */}
            <div className="grid grid-cols-4 gap-4">
              {getMetrics().map((metric, i) => (
                <div key={i} className="bg-black/40 rounded-lg p-5 border border-white/10 hover:border-cyan-500/30 transition-all group relative overflow-hidden">
                  <div className="absolute top-0 right-0 p-2 opacity-5 group-hover:opacity-10 transition-opacity">
                    <metric.icon className="w-12 h-12" />
                  </div>
                  <div className="flex items-center gap-2 mb-3 relative z-10">
                    <metric.icon className={`w-4 h-4 ${metric.color} group-hover:scale-110 transition-transform`} />
                    <span className="text-[10px] text-white/40 tracking-widest uppercase">{metric.label}</span>
                  </div>
                  <div className="text-3xl font-bold font-mono text-white tracking-tight relative z-10">
                    {metric.value?.toFixed(2) ?? '--'} <span className="text-sm text-white/20 font-normal">{metric.unit}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Mission Intelligence Data Lake */}
            <div className="bg-black/40 rounded-xl p-6 border border-white/10 relative overflow-hidden">
              <div className="absolute top-0 right-0 p-4 flex gap-2">
                <div className="flex items-center gap-1.5 px-2 py-0.5 bg-cyan-500/10 border border-cyan-500/20 rounded text-[8px] font-bold text-cyan-400 uppercase tracking-widest">
                  <Database className="w-3 h-3" />
                  Live Sync
                </div>
                {store.nasaCitations.length > 0 && (
                  <div className="flex items-center gap-1.5 px-2 py-0.5 bg-green-500/10 border border-green-500/20 rounded text-[8px] font-bold text-green-400 uppercase tracking-widest animate-pulse">
                    <CheckCircle className="w-3 h-3" />
                    NASA STI Hits: {store.nasaCitations.length}
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2 mb-6 border-b border-white/5 pb-3">
                <Globe className="w-4 h-4 text-purple-400" />
                <h3 className="text-xs font-bold text-white uppercase tracking-[0.2em]">Mission Intelligence Data Lake</h3>
              </div>

              <div className="grid grid-cols-3 gap-6">
                <div className="space-y-4">
                  <h4 className="text-[10px] text-white/30 uppercase font-black tracking-widest">Technical Discovery</h4>
                  {store.nasaCitations.length > 0 ? (
                    <div className="space-y-2">
                      {store.nasaCitations.slice(0, 2).map((cit, i) => (
                        <div key={i} className="bg-white/5 border border-white/5 p-3 rounded-lg hover:bg-white/10 transition-colors">
                          <p className="text-[10px] text-cyan-400 font-bold line-clamp-1">{cit.title}</p>
                          <p className="text-[8px] text-white/40 mt-1 uppercase tracking-tighter">ID: {cit.id}</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="border border-dashed border-white/10 rounded-lg p-4 text-center">
                      <p className="text-[10px] text-white/20 uppercase tracking-widest">Awaiting Discovery Trigger</p>
                    </div>
                  )}
                </div>

                <div className="space-y-4 border-l border-white/5 pl-6">
                  <h4 className="text-[10px] text-white/30 uppercase font-black tracking-widest">Global Analytics</h4>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-[9px] text-white/60">Fleet Success Rate</span>
                      <span className="text-[10px] text-green-400 font-mono font-bold">94.2%</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-[9px] text-white/60">Cross-Agency Ver.</span>
                      <span className="text-[10px] text-purple-400 font-mono font-bold">7 NODES</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-[9px] text-white/60">Protocol Fidelity</span>
                      <span className="text-[10px] text-cyan-400 font-mono font-bold">OPTIMAL</span>
                    </div>
                  </div>
                </div>

                <div className="space-y-4 border-l border-white/5 pl-6">
                  <h4 className="text-[10px] text-white/30 uppercase font-black tracking-widest">Mission Context</h4>
                  <div className="bg-black/60 rounded-lg p-3 border border-white/5 h-[80px] overflow-hidden">
                    <div className="flex items-center gap-2 mb-2">
                      <Shield className="w-3 h-3 text-cyan-400" />
                      <span className="text-[8px] text-white/60 font-bold uppercase tracking-widest tracking-tighter">Safety Integrity Level</span>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="text-2xl font-black text-white">ASIL-D</div>
                      <div className="flex-1 space-y-1">
                        <div className="h-1 w-full bg-white/5 rounded-full overflow-hidden">
                          <div className="h-full bg-cyan-400 w-[90%]" />
                        </div>
                        <div className="text-[7px] text-white/30 uppercase font-mono tracking-widest">Redundancy Verified</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="col-span-4 space-y-6">
            <div className="bg-black/40 rounded-xl p-4 border border-white/10">
              <div className="flex items-center gap-2 mb-4 font-bold border-b border-white/5 pb-2">
                <Wind className="w-4 h-4 text-cyan-400" />
                <span className="text-xs text-white/60 tracking-widest uppercase">Space Domain Awareness</span>
              </div>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-[10px] text-white/40 tracking-widest uppercase mb-1">Environmental Stress</div>
                    <div className="flex items-center gap-3">
                      <div className="text-2xl font-bold text-white font-mono">{store.environmental_stress.toFixed(2)}x</div>
                      <div className="flex-1 h-3 w-32 bg-white/5 rounded-full overflow-hidden border border-white/5">
                        <motion.div
                          className={`h-full ${store.environmental_stress > 1.5 ? 'bg-red-500 shadow-[0_0_10px_rgba(239,68,68,0.5)]' : 'bg-cyan-500'}`}
                          initial={{ width: 0 }}
                          animate={{ width: `${Math.min(100, (store.environmental_stress - 1) * 100)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-white/5 rounded-lg p-3 border border-white/5 text-center">
                    <div className="text-[10px] text-white/40 mb-1 uppercase tracking-tighter">Plasma Density</div>
                    <div className="text-sm font-bold text-cyan-400 font-mono">{store.spaceWeather?.solar_wind_density?.toFixed(2) || '--'} <span className="text-[8px] opacity-40">p/cm³</span></div>
                  </div>
                  <div className="bg-white/5 rounded-lg p-3 border border-white/5 text-center">
                    <div className="text-[10px] text-white/40 mb-1 uppercase tracking-tighter">Magnetic BZ</div>
                    <div className="text-sm font-bold text-cyan-400 font-mono">{store.spaceWeather?.magnetic_field_bz?.toFixed(2) || '--'} <span className="text-[8px] opacity-40">nT</span></div>
                  </div>
                </div>
              </div>
            </div>

            <NeuralReasoningFeed />

            <PopulationRisk exposure={store.populationImpact} />

            <div className="bg-black/40 rounded-xl p-4 border border-white/10 h-[220px] flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 font-bold"><Terminal className="w-3.5 h-3.5 text-cyan-400" /><span className="text-[10px] text-white/70 tracking-widest uppercase">Agent Cluster Log</span></div>
                <div className="flex items-center gap-1"><div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" /><span className="text-[9px] text-white/30 uppercase">Telemetry Hooked</span></div>
              </div>
              <div className="flex-1 overflow-y-auto space-y-1.5 pr-2 custom-scrollbar">
                {store.messages.slice(-20).map((msg, i) => (
                  <div key={i} className={`text-[10px] p-2 rounded border-l-2 ${msg.type === 'warning' ? 'bg-red-500/10 border-red-500 text-red-400' :
                    msg.type === 'result' ? 'bg-green-500/10 border-green-500 text-green-400' : 'bg-white/5 border-cyan-500 text-white/70'}`}>
                    <div className="flex items-center gap-2 mb-1"><span className="font-bold opacity-80">{msg.agent.toUpperCase()}</span><span className="text-[8px] text-white/20">{format(new Date(msg.timestamp), 'HH:mm:ss')}</span></div>
                    <div className="font-mono leading-relaxed">{msg.content}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-black/40 rounded-xl p-4 border border-white/10">
              <div className="flex items-center gap-2 mb-4"><Server className="w-4 h-4 text-cyan-400" /><span className="text-xs text-white/60 tracking-widest uppercase">Command & Control</span></div>
              <div className="space-y-3">
                <button
                  onClick={store.is_simulating ? stopSimulation : startSimulation}
                  className={`w-full py-3 px-4 rounded font-bold tracking-[0.2em] text-xs transition-all ${store.is_simulating ? 'bg-red-500/20 text-red-400 border border-red-500/50 hover:bg-red-500/30' : 'bg-green-500/20 text-green-400 border border-green-500/50 hover:bg-green-500/30 shadow-[0_0_15px_rgba(34,211,238,0.1)]'}`}
                >
                  {store.is_simulating ? <><Square className="w-4 h-4 inline mr-2" /> TERMINATE MISSION</> : <><Play className="w-4 h-4 inline mr-2" /> INITIATE SEQUENCE</>}
                </button>
                <div className="pt-3 border-t border-white/10 mt-2">
                  <div className="flex items-center justify-between mb-2 px-1">
                    <span className="text-[9px] text-amber-500 tracking-widest font-bold uppercase">Environmental Strike</span>
                  </div>
                  <button
                    onClick={() => axios.post(`${API_URL}/simulation/solar-flare`, { active: true })}
                    className="w-full py-2.5 px-3 bg-amber-500/10 text-amber-500 border border-amber-500/20 rounded text-[9px] font-bold tracking-[0.2em] hover:bg-amber-500/20 transition-all flex items-center justify-center gap-2 group"
                  >
                    <Wind className="w-3.5 h-3.5 group-hover:rotate-12 transition-transform" />
                    TRIGGER SOLAR FLARE
                  </button>
                </div>
                <div className="pt-3 border-t border-white/10">
                  <div className="flex items-center justify-between mb-2 px-1">
                    <span className="text-[9px] text-white/30 tracking-widest font-bold">FAULT INJECTION BUS</span>
                    {store.active_faults.length > 0 && <button onClick={clearFaults} className="text-[9px] text-red-400 hover:text-red-300 font-bold underline underline-offset-2">CLEAR ALL</button>}
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    {faultTypes.map((fault) => (
                      <button 
                        key={fault.id} 
                        onClick={() => injectFault(fault.id)} 
                        disabled={store.active_faults.includes(fault.id) || !store.is_simulating} 
                        className={`py-2 px-3 text-[10px] font-bold rounded border transition-colors ${store.active_faults.includes(fault.id) ? 'bg-red-500/20 text-red-400 border-red-500/50 cursor-not-allowed' : !store.is_simulating ? 'bg-white/5 text-white/20 border-white/10 cursor-not-allowed' : 'bg-white/5 text-white/60 border-white/10 hover:bg-white/10 hover:border-white/20'}`}
                      >
                        {fault.name.toUpperCase()}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
      <CrisisHUD />
      <EnhancedTechnicalIntel />

      <AnimatePresence>
        {showModal && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 bg-black/90 backdrop-blur-md z-50 flex items-center justify-center">
            <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.9, opacity: 0 }} className="bg-black/80 border border-red-500/50 rounded-2xl p-8 max-w-lg w-full mx-4 relative shadow-[0_0_50px_rgba(239,68,68,0.2)]">
              <button onClick={() => setShowModal(false)} className="absolute top-4 right-4 text-white/20 hover:text-white transition-colors"><XCircle className="w-6 h-6" /></button>
              <div className="flex items-center gap-4 mb-6"><div className="p-4 bg-red-500/20 rounded-xl border border-red-500/30"><AlertTriangle className="w-8 h-8 text-red-500" /></div><div><h2 className="text-xl font-bold text-white uppercase tracking-wider">Authorisation Required</h2><p className="text-xs text-white/40 tracking-widest mt-1">FDIR SURGICAL RECOVERY SEQUENCE</p></div></div>
              <div className="space-y-4 mb-6">
                <div className="bg-white/5 rounded-xl p-4 border border-white/10"><div className="text-[10px] text-white/30 mb-1 uppercase tracking-widest">Fault Identifier</div><div className="text-lg font-bold text-red-400 font-mono">{store.currentFault?.fault_type || 'SENSITIVE_ANOMALY'}</div></div>
                <div className="grid grid-cols-2 gap-4"><div className="bg-white/5 rounded-xl p-4 border border-white/10"><div className="text-[10px] text-white/30 mb-1 uppercase tracking-widest">Confidence</div><div className="text-2xl font-bold text-cyan-400 font-mono">98.8%</div></div><div className="bg-white/5 rounded-xl p-4 border border-white/10"><div className="text-[10px] text-white/30 mb-1 uppercase tracking-widest">Impact Radius</div><div className="text-2xl font-bold text-red-500 font-mono text-nowrap">{store.recovery_script?.population_at_risk?.toLocaleString() || 'Low'}</div></div></div>
              </div>
              <textarea value={approvalReason} onChange={(e) => setApprovalReason(e.target.value)} placeholder="Authorization ID or mission logs..." className="w-full bg-white/5 border border-white/10 rounded-xl p-4 text-sm text-white placeholder-white/20 mb-6 focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 outline-none transition-all resize-none" rows={3} />
              <div className="flex gap-4"><button onClick={() => submitApproval(false)} className="flex-1 py-4 bg-red-500/10 text-red-400 border border-red-500/30 rounded-xl font-bold tracking-widest hover:bg-red-500/20 transition-all uppercase text-xs">Reject Mission</button><button onClick={() => submitApproval(true)} className="flex-1 py-4 bg-green-500/20 text-green-400 border border-green-500/40 rounded-xl font-bold tracking-widest hover:bg-green-500/30 transition-all uppercase text-xs shadow-[0_0_20px_rgba(34,197,94,0.1)]">Authorize Sequence</button></div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
