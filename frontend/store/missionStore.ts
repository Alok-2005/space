import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';

// Type Definitions
interface Telemetry {
  voltage?: number;
  current?: number;
  temperature?: number;
  battery_soc?: number;
  battery_soh?: number;
  solar_flux?: number;
  torque?: { x: number; y: number; z: number };
  power_system?: {
    voltage_v: number;
    current_a: number;
    battery_soc_percent: number;
    battery_soh_percent: number;
    solar_flux_w_m2: number;
  };
  thermal?: {
    battery_temp_c: number;
  };
  data_source?: string;
}

interface Position {
  lat: number;
  lon: number;
  alt: number;
  velocity?: number;
}

interface SpaceWeather {
  kp_index: number;
  solar_wind_speed: number;
  solar_wind_density: number;
  magnetic_field_bz: number;
  alert_level: string;
}

interface AgentMessage {
  id?: string;
  agent: string;
  type: string;
  step?: string;
  content: string;
  timestamp: string;
  metadata?: any;
  elapsed_time?: string;
}

interface RecoveryScript {
  script_id: string;
  fault_type: string;
  priority: number;
  population_at_risk: number;
  estimated_duration: number;
  steps?: Array<{
    action: string;
    description?: string;
    safety_check?: string;
  }>;
}

interface PopulationExposure {
  total_exposed: number;
  max_density: number;
  risk_zones: Array<{
    name: string;
    density_per_km2: number;
    risk: string;
  }>;
  footprint: number;
  population_protected?: number;
  coverage_area_km2?: number;
}

interface Fault {
  fault_type: string;
  fault_description?: string;
  severity?: string;
  satellite_id?: string;
}

interface RecoveryPlan {
  mission_id?: string;
  procedure_name?: string;
  steps: Array<{
    step?: number;
    action: string;
    description?: string;
    safety_check?: string;
  }>;
  requires_authorization?: boolean;
}

// Mission State Interface
interface MissionState {
  // Connection
  connectionStatus: "connected" | "disconnected" | "error" | "connecting";

  // Core state
  workflow_status: string;
  healthScore: number;
  missionStartTime: string;

  // Live data
  telemetry: Telemetry | null;
  satellitePosition: Position | null;
  spaceWeather: SpaceWeather | null;
  environmental_stress: number;

  // JIT Mission Recovery
  reasoningLogs: string[];
  activeSOP: string | null;
  nasaCitations: any[];

  // Fault/recovery
  faultDetected: boolean;
  currentFault: Fault | null;
  awaitingAuthorization: boolean;
  recoveryPlan: RecoveryPlan | null;
  recovery_script: RecoveryScript | null;
  populationImpact: PopulationExposure | null;
  operator_approval: boolean | null;

  // Agent communication
  messages: AgentMessage[];

  // System
  is_connected: boolean;
  is_simulating: boolean;
  active_faults: string[];
  mission_elapsed: number;

  // Actions
  setConnectionStatus: (status: "connected" | "disconnected" | "error" | "connecting") => void;
  setTelemetry: (telemetry: Telemetry) => void;
  updateTelemetry: (data: any) => void;
  setSatellitePosition: (position: Position) => void;
  setSpaceWeather: (weather: SpaceWeather) => void;
  setWorkflowStatus: (status: string) => void;
  updateHealthScore: (score: number) => void;
  addMessage: (message: AgentMessage) => void;
  triggerFault: (fault: Fault) => void;
  clearFault: () => void;
  setRecoveryPlan: (plan: RecoveryPlan | null) => void;
  setRecoveryPending: (pending: boolean) => void;
  setRecoveryScript: (script: RecoveryScript | null) => void;
  setPopulationRisk: (risk: PopulationExposure | null) => void;
  setOperatorApproval: (approval: boolean | null) => void;
  setConnected: (connected: boolean) => void;
  setSimulating: (simulating: boolean) => void;
  addActiveFault: (fault: string) => void;
  removeActiveFault: (fault: string) => void;
  clearActiveFaults: () => void;
  setMissionElapsed: (elapsed: number) => void;
  executeRecovery: (reason: string) => void;
  abortRecovery: () => void;
  setReasoningLogs: (logs: string[]) => void;
  setActiveSOP: (sop: string | null) => void;
  setNasaCitations: (citations: any[]) => void;
  reset: () => void;
}

export const useMissionStore = create<MissionState>()(
  subscribeWithSelector((set, get) => ({
    // Initial state
    connectionStatus: "disconnected",
    workflow_status: 'monitoring',
    healthScore: 100,
    missionStartTime: new Date().toISOString(),
    telemetry: null,
    satellitePosition: null,
    spaceWeather: null,
    environmental_stress: 1.0,

    // JIT Mission Recovery Initial State
    reasoningLogs: [],
    activeSOP: null,
    nasaCitations: [],

    faultDetected: false,
    currentFault: null,
    awaitingAuthorization: false,
    recoveryPlan: null,
    recovery_script: null,
    populationImpact: null,
    operator_approval: null,
    messages: [],
    is_connected: false,
    is_simulating: false,
    active_faults: [],
    mission_elapsed: 0,

    // Actions
    setConnectionStatus: (connectionStatus) => set({ connectionStatus }),

    setTelemetry: (telemetry) => set({ telemetry }),

    updateTelemetry: (data) => {
      const current = get().telemetry || {};
      set({ telemetry: { ...current, ...data } });
    },

    setSatellitePosition: (satellitePosition) => set({ satellitePosition }),

    setSpaceWeather: (spaceWeather) => set({ spaceWeather }),

    setWorkflowStatus: (workflow_status) => {
      const prevStatus = get().workflow_status;
      if (prevStatus !== workflow_status) {
        console.log(`Status: ${prevStatus} → ${workflow_status}`);
        set({ workflow_status });
      }
    },

    updateHealthScore: (healthScore) => set({ healthScore }),

    addMessage: (message) => {
      const messages = get().messages;
      const newMessage = {
        ...message,
        id: message.id || `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
      };
      const newMessages = [...messages, newMessage].slice(-100);
      set({ messages: newMessages });
    },

    triggerFault: (currentFault) => {
      set({
        faultDetected: true,
        currentFault,
        workflow_status: 'crisis'
      });
    },

    clearFault: () => {
      set({
        faultDetected: false,
        currentFault: null,
        awaitingAuthorization: false,
        workflow_status: 'monitoring',
        reasoningLogs: [],
        activeSOP: null,
        nasaCitations: []
      });
    },

    setRecoveryPlan: (recoveryPlan) => {
      set({ recoveryPlan });
      if (recoveryPlan?.requires_authorization) {
        set({ awaitingAuthorization: true });
      }
    },

    setRecoveryPending: (recovery_pending) => {
      if (recovery_pending && !get().awaitingAuthorization) {
        console.log('Recovery pending - showing authorization modal');
      }
      set({ awaitingAuthorization: recovery_pending });
    },

    setRecoveryScript: (recovery_script) => set({ recovery_script }),

    setPopulationRisk: (population_risk) => {
      set({
        populationImpact: population_risk ? {
          ...population_risk,
          population_protected: population_risk.total_exposed,
          coverage_area_km2: population_risk.footprint
        } : null
      });
    },

    setOperatorApproval: (operator_approval) => set({ operator_approval }),

    setConnected: (is_connected) => set({ is_connected }),

    setSimulating: (is_simulating) => set({ is_simulating }),

    addActiveFault: (fault) => {
      const faults = get().active_faults;
      if (!faults.includes(fault)) {
        set({ active_faults: [...faults, fault] });
      }
    },

    removeActiveFault: (fault) => {
      set({ active_faults: get().active_faults.filter(f => f !== fault) });
    },

    clearActiveFaults: () => set({ active_faults: [] }),

    setMissionElapsed: (mission_elapsed) => set({ mission_elapsed }),

    executeRecovery: (reason) => {
      console.log('Executing recovery with reason:', reason);
      set({
        awaitingAuthorization: false,
        operator_approval: true,
        workflow_status: 'executing_recovery'
      });
    },

    abortRecovery: () => {
      console.log('Recovery aborted');
      set({
        awaitingAuthorization: false,
        operator_approval: false,
        workflow_status: 'monitoring'
      });
    },

    // JIT Actions
    setReasoningLogs: (reasoningLogs) => set({ reasoningLogs }),
    setActiveSOP: (activeSOP) => set({ activeSOP }),
    setNasaCitations: (nasaCitations) => set({ nasaCitations }),

    reset: () => set({
      workflow_status: 'monitoring',
      healthScore: 100,
      faultDetected: false,
      currentFault: null,
      awaitingAuthorization: false,
      recoveryPlan: null,
      recovery_script: null,
      operator_approval: null,
      messages: [],
      active_faults: [],
      reasoningLogs: [],
      activeSOP: null,
      nasaCitations: []
    }),
  }))
);

// Selectors for performance
export const selectTelemetry = (state: MissionState) => state.telemetry;
export const selectPosition = (state: MissionState) => state.satellitePosition;
export const selectHealthScore = (state: MissionState) => state.healthScore;
export const selectWorkflowStatus = (state: MissionState) => state.workflow_status;
export const selectMessages = (state: MissionState) => state.messages;
export const selectFaultDetected = (state: MissionState) => state.faultDetected;
export const selectConnectionStatus = (state: MissionState) => state.connectionStatus;
