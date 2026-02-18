"""
Real-Time Telemetry Generation Engine with Live Environmental Data
Generates realistic synthetic satellite data with real-world space weather stress
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from scipy.interpolate import interp1d
import random

from models.state import TelemetryPoint, OrbitalPosition


@dataclass
class SatelliteConfig:
    """Satellite physical configuration based on NASA PCoE battery models"""
    nominal_voltage: float = 28.0  # Volts
    nominal_current: float = 2.0   # Amperes
    max_current: float = 15.0      # Amperes during peak load
    battery_capacity_ah: float = 40.0
    battery_nominal_soh: float = 95.0
    solar_panel_area: float = 10.0  # m²
    solar_efficiency: float = 0.28
    thermal_mass: float = 100.0     # kg (approximate)
    eclipse_threshold: float = -0.5  # degrees (sun elevation)
    # NASA PCoE battery aging parameters
    battery_cycle_life: int = 3000  # cycles at 80% DOD
    battery_calendar_life_years: float = 15.0


class BatteryAgingModel:
    """
    NASA PCoE (Prognostics Center of Excellence) inspired battery aging model
    Models capacity fade and impedance rise based on real Li-ion degradation physics
    """
    
    def __init__(self, initial_soh: float = 95.0):
        self.soh = initial_soh
        self.cycle_count = 0
        self.total_charge_throughput = 0.0  # Ah
        self.temperature_history = []
        self.stress_cycles = 0  # Cycles under stress
        
        # NASA PCoE degradation model parameters
        self.activation_energy = 0.6  # eV (Arrhenius)
        self.boltzmann_ev = 8.617e-5  # eV/K
        self.reference_temp = 298.15  # 25°C
        
    def update(self, temperature: float, dod_delta: float, dt_hours: float, stress_multiplier: float = 1.0):
        """
        Update battery SOH based on operational conditions
        
        Args:
            temperature: Cell temperature in Celsius
            dod_delta: Depth of discharge change (%)
            dt_hours: Time step in hours
            stress_multiplier: Environmental stress factor
        """
        # Temperature stress (Arrhenius equation)
        temp_kelvin = temperature + 273.15
        temp_factor = np.exp(
            -self.activation_energy / (self.boltzmann_ev * temp_kelvin) +
            self.activation_energy / (self.boltzmann_ev * self.reference_temp)
        )
        
        # Calendar aging (accelerated by temperature)
        calendar_degradation = 0.001 * temp_factor * stress_multiplier * dt_hours / 24
        
        # Cycle aging (NASA PCoE rainflow-based approach)
        if dod_delta > 5:
            self.cycle_count += dod_delta / 100
            self.stress_cycles += stress_multiplier * (dod_delta / 100)
            # Degradation increases under stress
            cycle_degradation = 0.02 * stress_multiplier * (dod_delta / 100)
        else:
            cycle_degradation = 0
        
        # Total degradation
        total_degradation = (calendar_degradation + cycle_degradation) * stress_multiplier
        self.soh = max(70.0, self.soh - total_degradation)
        self.temperature_history.append(temperature)
        
        # Keep history manageable
        if len(self.temperature_history) > 1000:
            self.temperature_history = self.temperature_history[-500:]
    
    def get_rul_hours(self) -> float:
        """
        Estimate Remaining Useful Life (RUL) using NASA PCoE methodology
        Based on current degradation trajectory
        """
        if len(self.temperature_history) < 10:
            return 8760 * 2  # Default 2 years
        
        # Calculate recent degradation rate
        recent_temps = self.temperature_history[-100:]
        avg_temp = np.mean(recent_temps)
        
        # Project future degradation with current stress
        temp_kelvin = avg_temp + 273.15
        temp_factor = np.exp(
            -self.activation_energy / (self.boltzmann_ev * temp_kelvin) +
            self.activation_energy / (self.boltzmann_ev * self.reference_temp)
        )
        
        # Assume average 1 equivalent full cycle per day
        daily_degradation = 0.001 * temp_factor + 0.02 / 30
        remaining_capacity = self.soh - 80.0  # End of life at 80% SOH
        
        if daily_degradation > 0:
            rul_days = remaining_capacity / daily_degradation
            return rul_days * 24
        return 0


class RealTimeTelemetryEngine:
    """
    Real-time telemetry engine using live environmental data
    Generates physics-based telemetry with real-world space weather stress
    """
    
    def __init__(self, config: Optional[SatelliteConfig] = None):
        self.config = config or SatelliteConfig()
        self.base_solar_flux = 1361.0  # W/m² (solar constant)
        self.battery_model = BatteryAgingModel(self.config.battery_nominal_soh)
        
        # State tracking
        self.current_soc = 100.0
        self.current_temp = 20.0
        self.reaction_wheel_speeds = np.array([0.0, 0.0, 0.0])
        
        # Fault injection - only when manually triggered
        self.injected_faults: Dict[str, any] = {}
        self.fault_active = False
        
        # Telemetry history for analysis
        self.history: List[TelemetryPoint] = []
        self.max_history = 1000
        
        # Command state - modified by recovery actions
        self.command_state = {
            'power_mode': 'NOMINAL', # NOMINAL, POWER_SAFE
            'payload_enabled': True,
            'array_mode': 'NOMINAL',
            'heaters_enabled': True,
            'louver_pos': 0.5 # 0.0 closed, 1.0 open
        }
        
    def set_fault(self, fault_type: str, params: Dict):
        """Inject a fault - ONLY called when user clicks fault button"""
        self.injected_faults[fault_type] = params
        self.fault_active = True
        print(f"⚡ MANUAL FAULT INJECTED: {fault_type} with params {params}")
    
    def set_fault_injection(self, satellite_id: str, fault_type: str, params: Dict):
        """Inject a fault - compatible with dynamic config service"""
        self.injected_faults[fault_type] = params
        self.fault_active = True
        print(f"⚡ FAULT INJECTED: {fault_type} on {satellite_id} with params {params}")
    
    def clear_fault_injection(self, satellite_id: str = None):
        """Clear fault injection for a specific satellite or all"""
        self.injected_faults = {}
        self.fault_active = False
        if satellite_id:
            print(f"✅ Fault cleared for {satellite_id}")
        else:
            print("✅ All faults cleared")
        
    def clear_faults(self):
        """Clear ONLY the manually injected faults"""
        self.injected_faults = {}
        self.fault_active = False
        print("✅ Injected faults CLEARED")
        
    def reset_simulation(self):
        """Reset everything to factory nominal including recovery actions"""
        self.injected_faults = {}
        self.fault_active = False
        self.command_state = {
            'power_mode': 'NOMINAL',
            'payload_enabled': True,
            'array_mode': 'NOMINAL',
            'heaters_enabled': True,
            'louver_pos': 0.5
        }
        print("🌌 Simulation reset to baseline NOMINAL")
        
    def execute_command(self, command: str):
        """Parse and execute a mission control command in the simulation"""
        cmd = command.upper()
        if 'DISABLE(PAYLOAD' in cmd or 'SUBSYS_DISABLE' in cmd:
            self.command_state['payload_enabled'] = False
            print("     🛰️  SIM: Payload power disabled")
        elif 'SET_MODE(POWER_SAFE' in cmd:
            self.command_state['power_mode'] = 'POWER_SAFE'
            print("     🛰️  SIM: Power safe mode active (Load -50%)")
        elif 'SET_ARRAY_MODE(HIGH_GAIN)' in cmd:
            self.command_state['array_mode'] = 'HIGH_GAIN'
            print("     🛰️  SIM: Solar arrays in HIGH_GAIN mode (+20% efficiency)")
        elif 'TCS_SET_LOUVER_POSITION(100PCT_OPEN)' in cmd:
            self.command_state['louver_pos'] = 1.0
            print("     🛰️  SIM: Thermal louvers 100% open")
        elif 'EPS_SWITCH_BUS' in cmd:
            print("     🛰️  SIM: Switched to redundant power bus")
        
    def _calculate_sun_angle(self, position: OrbitalPosition) -> float:
        """Calculate sun elevation angle relative to satellite"""
        hour_angle = (position.longitude % 360) / 15  # Hours from noon
        sun_elevation = 90 - abs(hour_angle * 15) + np.sin(np.radians(position.latitude)) * 23.5
        return sun_elevation
        
    def _calculate_power_generation(self, sun_elevation: float, stress_multiplier: float = 1.0) -> float:
        """Calculate solar panel power output with environmental stress"""
        if sun_elevation < self.config.eclipse_threshold:
            return 0.0  # Eclipse
        
        # Angle of incidence effect
        incidence_factor = max(0, np.cos(np.radians(90 - sun_elevation)))
        
        # Environmental stress affects solar panel efficiency
        # At high levels (K-index > 7), efficiency drops significantly due to particle flux
        panel_efficiency = self.config.solar_efficiency * (1.0 / (stress_multiplier ** 0.5))
        
        power = (
            self.base_solar_flux * 
            self.config.solar_panel_area * 
            panel_efficiency * 
            incidence_factor
        )
        
        return power
        
    def _update_thermal_model(self, power_generated: float, power_consumed: float,
                             sun_elevation: float, stress_multiplier: float = 1.0,
                             dt_seconds: float = 1.0) -> float:
        """
        Advanced thermal model with environmental stress
        """
        # Solar heating
        if sun_elevation > self.config.eclipse_threshold:
            solar_heating = 1361 * 0.1 * max(0, np.cos(np.radians(90 - sun_elevation)))
        else:
            solar_heating = 0
        
        # Internal heating (inefficiencies) - increased during high load
        internal_heating = power_consumed * 0.1 * stress_multiplier
        
        # Environmental thermal stress
        env_thermal_stress = 0
        if stress_multiplier > 1.3:
            env_thermal_stress = np.random.uniform(0.5, 3) * (stress_multiplier - 1.0)
        
        # Radiative cooling (Stefan-Boltzmann law)
        temp_kelvin = self.current_temp + 273.15
        cooling = 5.67e-8 * 0.85 * 10 * (temp_kelvin**4 - 273.15**4) / self.config.thermal_mass
        
        # Temperature change
        dT = (solar_heating + internal_heating + env_thermal_stress - cooling) * dt_seconds / 1000
        self.current_temp += dT
        
        # Keep in realistic bounds
        self.current_temp = np.clip(self.current_temp, -50, 80)
        
        return self.current_temp
        
    def generate_telemetry(self, position: OrbitalPosition, 
                          dt_seconds: float = 1.0,
                          environmental_stress: float = 1.0) -> TelemetryPoint:
        """
        Generate telemetry based on real-world orbital position and environmental conditions
        
        Args:
            position: Current satellite orbital position
            dt_seconds: Time step
            environmental_stress: Multiplier from NOAA space weather data
        """
        # Calculate sun angle
        sun_elevation = self._calculate_sun_angle(position)
        
        # Radiation-Induced Fault Trigger (JIT Logic)
        # If stress from NOAA K-index is dangerously high (> 1.6 corresponding to Kp > 7)
        if environmental_stress > 1.6 and not self.fault_active:
            # 5% chance per update of a radiation-induced SEU (Single Event Upset)
            if random.random() < 0.05:
                print(f"🚨 RADIATION SEU DETECTED due to High Environmental Stress ({environmental_stress:.1f})")
                self.set_fault("radiation_seu", {
                    "cause": "Solar Flare / Geomagnetic Storm",
                    "severity": "CRITICAL",
                    "component": "ADCS/Control Processing"
                })
        
        # Power calculations with environmental stress
        power_generated = self._calculate_power_generation(sun_elevation, environmental_stress)
        
        # Determine power consumption based on mode
        load_multiplier = 1.0
        if self.command_state['power_mode'] == 'POWER_SAFE':
            load_multiplier *= 0.5
        if not self.command_state['payload_enabled']:
            load_multiplier *= 0.6
            
        if self.fault_active and 'high_power_drain' in self.injected_faults:
            base_consumption = self.injected_faults['high_power_drain'].get('multiplier', 3.0) * self.config.nominal_current * self.config.nominal_voltage
        else:
            base_consumption = self.config.nominal_current * self.config.nominal_voltage * load_multiplier
        
        # Add variation based on operational mode
        consumption_variation = np.random.normal(0, 0.05)
        power_consumed = base_consumption * (1 + consumption_variation)
        
        # Battery management with NASA PCoE aging model
        if power_generated > power_consumed:
            # Charging
            charge_power = min(power_generated - power_consumed, 
                             self.config.battery_capacity_ah * self.config.nominal_voltage * 0.3)
            charge_ah = (charge_power / self.config.nominal_voltage) * (dt_seconds / 3600)
            old_soc = self.current_soc
            self.current_soc = min(100, self.current_soc + (charge_ah / self.config.battery_capacity_ah) * 100)
            
            # Cap SOC by SOH - capacity limited by health
            self.current_soc = min(self.current_soc, self.battery_model.soh)
            dod_delta = abs(self.current_soc - old_soc)
        else:
            # Discharging
            discharge_ah = ((power_consumed - power_generated) / self.config.nominal_voltage) * (dt_seconds / 3600)
            old_soc = self.current_soc
            self.current_soc = max(0, self.current_soc - (discharge_ah / self.config.battery_capacity_ah) * 100)
            
            # Cap SOC by SOH - realistically capacity decreases as battery ages
            self.current_soc = min(self.current_soc, self.battery_model.soh)
            dod_delta = abs(old_soc - self.current_soc)
        
        # Update battery SOH with environmental stress
        self.battery_model.update(self.current_temp, dod_delta, dt_seconds / 3600, environmental_stress)
        
        # Update thermal model
        temperature = self._update_thermal_model(power_generated, power_consumed,
                                                sun_elevation, environmental_stress, dt_seconds)
        
        # Reaction wheel dynamics
        torque_noise = np.random.normal(0, 0.0001, 3)
        
        # Voltage depends on current load and SOC (Physics: discharge curve)
        # SOC effect: drop 2V as SOC goes 100->0
        soc_voltage_drop = (1.0 - (self.current_soc / 100.0)) * 2.0
        # Load effect: drop 1V at max current
        load_voltage_drop = (power_consumed / (self.config.max_current * self.config.nominal_voltage)) * 1.5
        
        voltage = self.config.nominal_voltage - load_voltage_drop - soc_voltage_drop
        voltage += np.random.normal(0, 0.01 * environmental_stress)
        
        # Current calculation
        current = power_consumed / voltage if voltage > 0 else 0
        
        # Solar flux affected by environmental conditions (calculate before fault injection)
        solar_flux = self.base_solar_flux * (0.8 + 0.2 * environmental_stress)
        
        # Apply MANUAL fault injections only
        if self.fault_active:
            # Voltage drop fault
            if 'voltage_drop' in self.injected_faults:
                factor = self.injected_faults['voltage_drop'].get('factor', 0.8)
                min_voltage = self.injected_faults['voltage_drop'].get('min_voltage', 20.0)
                voltage = max(min_voltage, voltage * factor)
            
            # Thermal anomaly fault
            if 'thermal_anomaly' in self.injected_faults:
                offset = self.injected_faults['thermal_anomaly'].get('offset', 40)
                temperature += offset
            
            # Battery fault - rapid discharge
            if 'battery_fault' in self.injected_faults or 'battery_degradation' in self.injected_faults:
                discharge_rate = self.injected_faults.get('battery_fault', {}).get('discharge_rate', 0.95)
                if 'battery_degradation' in self.injected_faults:
                    discharge_rate = self.injected_faults['battery_degradation'].get('discharge_rate', 0.95)
                self.current_soc = max(0, self.current_soc * discharge_rate)
            
            # Reaction wheel fault - jitter
            if 'reaction_wheel_fault' in self.injected_faults or 'reaction_wheel_jitter' in self.injected_faults:
                jitter = self.injected_faults.get('reaction_wheel_fault', {}).get('jitter', 0.01)
                if 'reaction_wheel_jitter' in self.injected_faults:
                    jitter = self.injected_faults['reaction_wheel_jitter'].get('jitter', 0.01)
                torque_noise += np.random.normal(0, jitter, 3)
            
            # Radiation induced fault
            if 'radiation_induced' in self.injected_faults or 'radiation_seu' in self.injected_faults or 'RADIATION_INDUCED' in self.injected_faults:
                voltage *= 0.95
                self.current_soc = max(0, self.current_soc * 0.98)
                torque_noise += np.random.normal(0, 0.01, 3)
            
            # Communication loss fault
            if 'communication_loss' in self.injected_faults or 'communication' in self.injected_faults:
                # Comms subsystem off reduces current draw
                current *= 0.7 
                # Simulate signal degradation by dropping solar_flux (used as proxy for link quality here)
                solar_flux *= 0.1
            
            # Solar panel degradation - affects solar flux
            if 'solar_panel_degradation' in self.injected_faults:
                efficiency_drop = self.injected_faults['solar_panel_degradation'].get('efficiency_drop', 0.8)
                solar_flux *= efficiency_drop
            
            # High power drain fault
            if 'high_power_drain' in self.injected_faults:
                drain_mult = self.injected_faults['high_power_drain'].get('multiplier', 3.0)
                current *= drain_mult
        
        # Create telemetry point
        torque_x, torque_y, torque_z = torque_noise
        
        telemetry = TelemetryPoint(
            timestamp=position.timestamp,
            voltage=round(voltage, 3),
            current=round(current, 3),
            temperature=round(temperature, 2),
            torque_x=round(torque_x, 6),
            torque_y=round(torque_y, 6),
            torque_z=round(torque_z, 6),
            solar_flux=round(solar_flux, 2),
            battery_soc=round(self.current_soc, 2),
            battery_soh=round(self.battery_model.soh, 2)
        )
        
        # Store in history
        self.history.append(telemetry)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
        
        return telemetry
        
    def get_rul_hours(self) -> float:
        """Get battery RUL estimate"""
        return self.battery_model.get_rul_hours()