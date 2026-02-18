import { create } from 'zustand';
import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface FaultType {
  id: string;
  name: string;
  category: string;
  severity: 'critical' | 'warning' | 'info';
  description: string;
  auto_recoverable: boolean;
  parameters: Record<string, any>;
}

interface Subsystem {
  id: string;
  name: string;
  category: string;
  health_calculation: string;
  icon: string;
  weight: number;
  parameters: Record<string, any>;
}

interface TelemetryConfig {
  battery: {
    nominal_capacity_ah: number;
    nominal_voltage: number;
    max_temperature_c: number;
    min_temperature_c: number;
    optimal_soc_min: number;
    optimal_soc_max: number;
    aging: {
      activation_energy: number;
      arrhenius_coefficient: number;
      cycle_degradation_rate: number;
    };
  };
  thermal: {
    nominal_temp_c: number;
    warning_threshold_c: number;
    critical_threshold_c: number;
    optimal_range_min: number;
    optimal_range_max: number;
  };
  power: {
    nominal_voltage: number;
    min_voltage: number;
    max_voltage: number;
    solar_flux_nominal: number;
  };
  attitude: {
    nominal_angular_velocity: number;
    max_angular_velocity: number;
  };
  update_interval_ms: number;
}

interface MissionConfig {
  name: string;
  description: string;
  satellite_id: string;
  default_catalog_id: number;
  health_score_weights: {
    soh: number;
    soc: number;
    temp: number;
  };
}

interface UIConfig {
  theme: {
    primary_color: string;
    secondary_color: string;
    warning_color: string;
    danger_color: string;
    success_color: string;
  };
  refresh_interval_ms: number;
  max_log_messages: number;
  telemetry_history_points: number;
}

interface PopulationRiskConfig {
  default_footprint_km2: number;
  default_density: number;
  high_risk_threshold: number;
  medium_risk_threshold: number;
  data_source: string;
}

interface SpaceWeatherConfig {
  kp_warning: number;
  kp_critical: number;
  solar_wind_normal: number;
  solar_wind_warning: number;
  poll_interval_seconds: number;
  fault_trigger_kp: number;
  fault_cooldown_minutes: number;
}

interface ConfigState {
  // Configuration data
  faultTypes: FaultType[];
  subsystems: Subsystem[];
  telemetry: TelemetryConfig | null;
  mission: MissionConfig | null;
  ui: UIConfig | null;
  populationRisk: PopulationRiskConfig | null;
  spaceWeather: SpaceWeatherConfig | null;
  nasaNtrs: any | null;
  
  // Loading state
  isLoading: boolean;
  isInitialized: boolean;
  error: string | null;
  lastUpdated: string | null;
  
  // Actions
  fetchAllConfig: () => Promise<void>;
  fetchFaultTypes: () => Promise<void>;
  fetchSubsystems: () => Promise<void>;
  refreshConfig: () => Promise<void>;
  getFaultType: (id: string) => FaultType | undefined;
  getSubsystem: (id: string) => Subsystem | undefined;
}

export const useConfigStore = create<ConfigState>((set, get) => ({
  // Initial state
  faultTypes: [],
  subsystems: [],
  telemetry: null,
  mission: null,
  ui: null,
  populationRisk: null,
  spaceWeather: null,
  nasaNtrs: null,
  
  isLoading: false,
  isInitialized: false,
  error: null,
  lastUpdated: null,
  
  // Fetch all configuration
  fetchAllConfig: async () => {
    set({ isLoading: true, error: null });
    
    try {
      const response = await axios.get(`${API_URL}/config/`);
      const { config } = response.data;
      
      set({
        faultTypes: config.faults?.types || [],
        subsystems: config.subsystems || [],
        telemetry: config.telemetry || null,
        mission: config.mission || null,
        ui: config.ui || null,
        populationRisk: config.population_risk || null,
        spaceWeather: config.space_weather || null,
        nasaNtrs: config.nasa_ntrs || null,
        isInitialized: true,
        isLoading: false,
        lastUpdated: response.data.timestamp,
      });
    } catch (error: any) {
      console.error('Failed to fetch configuration:', error);
      set({
        error: error.message || 'Failed to fetch configuration',
        isLoading: false,
      });
    }
  },
  
  // Fetch fault types
  fetchFaultTypes: async () => {
    try {
      const response = await axios.get(`${API_URL}/config/faults/types`);
      set({
        faultTypes: response.data.fault_types || [],
      });
    } catch (error: any) {
      console.error('Failed to fetch fault types:', error);
    }
  },
  
  // Fetch subsystems
  fetchSubsystems: async () => {
    try {
      const response = await axios.get(`${API_URL}/config/subsystems`);
      set({
        subsystems: response.data.subsystems || [],
      });
    } catch (error: any) {
      console.error('Failed to fetch subsystems:', error);
    }
  },
  
  // Refresh configuration
  refreshConfig: async () => {
    set({ isLoading: true });
    
    try {
      await axios.post(`${API_URL}/config/refresh`);
      await get().fetchAllConfig();
    } catch (error: any) {
      console.error('Failed to refresh configuration:', error);
      set({ error: error.message, isLoading: false });
    }
  },
  
  // Get specific fault type
  getFaultType: (id: string) => {
    return get().faultTypes.find(f => f.id === id);
  },
  
  // Get specific subsystem
  getSubsystem: (id: string) => {
    return get().subsystems.find(s => s.id === id);
  },
}));
