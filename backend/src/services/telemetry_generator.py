"""
NASA PCoE (Prognostics Center of Excellence) Based Telemetry Generator
Generates synthetic satellite telemetry using physics-informed battery aging models
"""

import os
import random
import math
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import asyncio
import numpy as np
from scipy.stats import norm

logger = logging.getLogger(__name__)

class BatteryModel:
    """
    NASA PCoE-inspired battery degradation model
    Implements electrochemical aging physics
    """
    
    def __init__(self, initial_capacity_ah: float = 40.0):
        self.capacity_nominal = initial_capacity_ah  # Ah
        self.capacity_current = initial_capacity_ah
        self.cycle_count = 0
        self.temperature_history: List[float] = []
        self.dod_history: List[float] = []  # Depth of Discharge
        self.soh = 100.0  # State of Health (%)
        
        # Aging parameters (from NASA PCoE research)
        self.activation_energy = 0.6  # eV
        self.arrhenius_coefficient = 1.5e12
        self.cycle_degradation_rate = 0.001  # % per cycle
        
    def update(
        self, 
        time_delta_hours: float,
        temperature_c: float,
        current_a: float,
        solar_flux: float,
        space_weather: Optional[Dict] = None
    ) -> Tuple[float, float]:
        """
        Update battery state based on operational conditions
        Returns (soc, soh)
        """
        # Calculate Depth of Discharge (simplified)
        dod = abs(current_a) / self.capacity_current * 100
        self.dod_history.append(dod)
        
        # Temperature stress factor (Arrhenius equation)
        temp_kelvin = temperature_c + 273.15
        thermal_stress = self.arrhenius_coefficient * math.exp(
            -self.activation_energy / (8.617e-5 * temp_kelvin)
        )
        
        # Cycle aging
        self.cycle_count += abs(current_a) * time_delta_hours / (2 * self.capacity_current)
        cycle_aging = self.cycle_count * self.cycle_degradation_rate
        
        # Calendar aging (thermal)
        calendar_aging = thermal_stress * time_delta_hours / (24 * 365) * 0.5
        
        # Space weather stress (radiation damage)
        radiation_stress = 0.0
        if space_weather:
            kp = space_weather.get("kp_index", 0)
            radiation_stress = kp * 0.001 * time_delta_hours / 24
        
        # Solar panel degradation
        solar_stress = max(0, (solar_flux - 1361)) / 1000 * 0.0001
        
        # Update State of Health
        total_degradation = cycle_aging + calendar_aging + radiation_stress + solar_stress
        self.soh = max(50.0, 100.0 - total_degradation)
        
        # Update capacity
        self.capacity_current = self.capacity_nominal * (self.soh / 100.0)
        
        # Calculate State of Charge (SOC)
        soc = self._calculate_soc(current_a, time_delta_hours, solar_flux)
        
        return soc, self.soh
    
    def _calculate_soc(
        self, 
        current_a: float, 
        time_delta_hours: float,
        solar_flux: float
    ) -> float:
        """Calculate State of Charge based on charge/discharge"""
        # Simplified coulomb counting
        charge_efficiency = 0.95 if current_a > 0 else 1.0
        delta_soc = (current_a * time_delta_hours * charge_efficiency) / self.capacity_current * 100
        
        # Base SOC (randomized for demo, would come from actual measurements)
        base_soc = 75.0
        
        soc = max(0.0, min(100.0, base_soc + delta_soc))
        return soc

class TelemetryGenerator:
    """
    Generates realistic satellite telemetry based on:
    - NASA PCoE Battery Aging Models
    - Real-time space weather data
    - Orbital mechanics (eclipse periods, sun angle)
    - Fault injection capabilities
    """
    
    def __init__(self):
        self.batteries: Dict[str, BatteryModel] = {}
        self.telemetry_history: Dict[str, List[Dict]] = {}
        self.fault_injections: Dict[str, Dict] = {}
        self.base_parameters = {
            "nominal_voltage": 28.0,
            "nominal_temp": 20.0,
            "nominal_angular_velocity": 0.001,
        }
        
    def initialize_satellite(self, satellite_id: str):
        """Initialize telemetry generation for a satellite"""
        self.batteries[satellite_id] = BatteryModel(initial_capacity_ah=40.0)
        self.telemetry_history[satellite_id] = []
        logger.info(f"Satellite telemetry initialized: {satellite_id}")
        
    def set_fault_injection(
        self, 
        satellite_id: str, 
        fault_type: str, 
        params: Optional[Dict] = None
    ):
        """Inject a fault into telemetry generation"""
        self.fault_injections[satellite_id] = {
            "type": fault_type,
            "params": params or {},
            "injected_at": datetime.utcnow().isoformat()
        }
        logger.warning(f"Fault injected: {fault_type} on {satellite_id}")
        
    def clear_fault_injection(self, satellite_id: str):
        """Clear fault injection for a specific satellite"""
        if satellite_id in self.fault_injections:
            del self.fault_injections[satellite_id]
            logger.info(f"Fault cleared: {satellite_id}")
    
    def reset_simulation(self):
        """Clear all fault injections across all satellites"""
        fault_count = len(self.fault_injections)
        self.fault_injections.clear()
        logger.info(f"All faults cleared: {fault_count} faults removed")
    
    async def generate(
        self,
        satellite_id: str,
        physics_informed: bool = True,
        space_weather: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Generate telemetry packet for satellite
        
        Args:
            satellite_id: Target satellite ID
            physics_informed: Use physics-based models vs random
            space_weather: Current space weather conditions
        """
        if satellite_id not in self.batteries:
            self.initialize_satellite(satellite_id)
        
        battery = self.batteries[satellite_id]
        
        # Get environmental stress from space weather
        solar_wind_speed = space_weather.get("solar_wind_speed", 400) if space_weather else 400
        kp_index = space_weather.get("kp_index", 0) if space_weather else 0
        
        # Calculate environmental stress factor
        env_stress = self._calculate_environmental_stress(solar_wind_speed, kp_index)
        
        # Generate base telemetry
        if physics_informed:
            telemetry = self._generate_physics_informed(
                satellite_id, battery, env_stress, space_weather
            )
        else:
            telemetry = self._generate_random_telemetry(satellite_id)
        
        # Apply fault injection if active
        if satellite_id in self.fault_injections:
            telemetry = self._apply_fault(telemetry, self.fault_injections[satellite_id])
        
        # Store in history
        self.telemetry_history[satellite_id].append(telemetry)
        if len(self.telemetry_history[satellite_id]) > 1000:
            self.telemetry_history[satellite_id].pop(0)
        
        return telemetry
    
    def _generate_physics_informed(
        self,
        satellite_id: str,
        battery: BatteryModel,
        env_stress: float,
        space_weather: Optional[Dict]
    ) -> Dict[str, Any]:
        """Generate telemetry using physics-based models"""
        
        # Current time simulation
        time_delta = 1.0 / 60  # 1 second in hours
        
        # Simulate orbital conditions
        sun_angle = self._calculate_sun_angle()
        eclipse = sun_angle < -10  # Simplified eclipse detection
        
        # Battery current based on solar illumination
        if eclipse:
            solar_flux = 0
            current_a = -5.0  # Discharging
        else:
            solar_flux = 1361 * max(0, math.cos(math.radians(sun_angle)))
            current_a = 2.0 + (solar_flux - 1000) / 500  # Charging
        
        # Temperature based on sun angle and space weather
        base_temp = self.base_parameters["nominal_temp"]
        solar_heating = (solar_flux / 1361) * 40  # 0-40C heating
        env_heating = env_stress * 10  # Additional heating from solar wind
        temperature = base_temp + solar_heating + env_heating + random.gauss(0, 2)
        
        # Update battery model
        soc, soh = battery.update(
            time_delta_hours=time_delta,
            temperature_c=temperature,
            current_a=current_a,
            solar_flux=solar_flux,
            space_weather=space_weather
        )
        
        # Voltage based on SOC (simplified discharge curve)
        nominal_voltage = self.base_parameters["nominal_voltage"]
        voltage = nominal_voltage * (0.8 + 0.2 * (soc / 100))
        voltage += random.gauss(0, 0.2)  # Noise
        
        # Attitude control (reaction wheels)
        angular_velocity = self.base_parameters["nominal_angular_velocity"]
        angular_velocity += env_stress * 0.0001  # Environmental disturbance
        angular_velocity += random.gauss(0, 0.0001)
        
        # Solar panel degradation
        panel_efficiency = 100 - (battery.soh - 100) * 0.5  # Linked to battery SOH
        panel_efficiency += random.gauss(0, 1)
        panel_efficiency = max(50, min(100, panel_efficiency))
        
        telemetry = {
            "timestamp": datetime.utcnow().isoformat(),
            "satellite_id": satellite_id,
            "power_system": {
                "voltage_v": round(voltage, 3),
                "current_a": round(current_a, 3),
                "power_w": round(voltage * current_a, 3),
                "battery_soc_percent": round(soc, 2),
                "battery_soh_percent": round(soh, 2),
                "solar_flux_w_m2": round(solar_flux, 2),
                "panel_efficiency_percent": round(panel_efficiency, 2),
                "in_eclipse": eclipse
            },
            "thermal": {
                "battery_temp_c": round(temperature, 2),
                "bus_temp_c": round(temperature + random.gauss(0, 3), 2),
                "solar_panel_temp_c": round(temperature + 20 + solar_heating, 2)
            },
            "attitude": {
                "angular_velocity_rads": round(angular_velocity, 6),
                "sun_angle_deg": round(sun_angle, 2),
                "eclipse": eclipse
            },
            "environmental_stress": {
                "stress_factor": round(env_stress, 4),
                "solar_wind_contribution": round(env_stress * 10, 2),
                "kp_index": space_weather.get("kp_index", 0) if space_weather else 0
            },
            "data_source": "NASA PCoE Battery Aging Model + Real-time Space Weather"
        }
        
        return telemetry
    
    def _generate_random_telemetry(self, satellite_id: str) -> Dict[str, Any]:
        """Generate random telemetry (fallback mode)"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "satellite_id": satellite_id,
            "power_system": {
                "voltage_v": round(random.uniform(26, 30), 3),
                "current_a": round(random.uniform(-10, 5), 3),
                "battery_soc_percent": round(random.uniform(40, 95), 2),
                "battery_soh_percent": round(random.uniform(70, 100), 2)
            },
            "thermal": {
                "battery_temp_c": round(random.uniform(15, 35), 2)
            },
            "data_source": "Random Simulation"
        }
    
    def _calculate_environmental_stress(
        self, 
        solar_wind_speed: float, 
        kp_index: float
    ) -> float:
        """
        Calculate environmental stress factor
        Based on NOAA space weather impact on satellites
        """
        # Normal solar wind speed is ~400 km/s
        wind_stress = max(0, (solar_wind_speed - 400) / 600)
        
        # Kp index contribution
        kp_stress = kp_index / 9.0  # Max Kp is 9
        
        # Combined stress factor (0-1 scale)
        total_stress = min(1.0, (wind_stress + kp_stress) / 2)
        
        return total_stress
    
    def _calculate_sun_angle(self) -> float:
        """Calculate sun angle (simplified)"""
        # Simplified model - varies between -90 and +90
        import time
        t = time.time()
        angle = 45 * math.sin(t / 3600)  # Hourly variation
        return angle
    
    def _apply_fault(
        self,
        telemetry: Dict,
        fault: Dict
    ) -> Dict:
        """Apply fault injection to telemetry using dynamic configuration"""
        fault_type = fault["type"]
        params = fault.get("params", {})

        # Apply fault based on type with dynamic parameters
        if fault_type == "battery_fault" or fault_type == "battery_degradation":
            # Rapid discharge simulation
            discharge_rate = params.get("discharge_rate", 0.95)
            voltage_factor = params.get("voltage_factor", 0.85)
            telemetry["power_system"]["battery_soc_percent"] *= discharge_rate
            telemetry["power_system"]["voltage_v"] *= voltage_factor

        elif fault_type == "thermal_anomaly":
            # Excessive heating
            offset = params.get("offset", 40)
            telemetry["thermal"]["battery_temp_c"] += offset

        elif fault_type == "voltage_drop":
            # Power system fault
            factor = params.get("factor", 0.75)
            min_voltage = params.get("min_voltage", 20.0)
            telemetry["power_system"]["voltage_v"] = max(
                min_voltage,
                telemetry["power_system"]["voltage_v"] * factor
            )

        elif fault_type == "reaction_wheel_fault" or fault_type == "reaction_wheel_jitter":
            # Reaction wheel saturation
            if "attitude" in telemetry:
                jitter = params.get("jitter", 0.01)
                telemetry["attitude"]["angular_velocity_rads"] += random.gauss(0, jitter)
                if "fault_flags" not in telemetry:
                    telemetry["fault_flags"] = []
                telemetry["fault_flags"].append("REACTION_WHEEL_JITTER")

        elif fault_type == "radiation_induced" or fault_type == "RADIATION_INDUCED":
            # Memory errors, sensor noise from radiation
            voltage_factor = params.get("voltage_factor", 0.95)
            soh_factor = params.get("soh_factor", 0.98)
            noise = params.get("sensor_noise", 0.01)

            telemetry["power_system"]["voltage_v"] *= voltage_factor
            telemetry["power_system"]["battery_soh_percent"] *= soh_factor
            if "attitude" in telemetry:
                telemetry["attitude"]["angular_velocity_rads"] += random.gauss(0, noise)
            if "fault_flags" not in telemetry:
                telemetry["fault_flags"] = []
            telemetry["fault_flags"].extend(["MEMORY_ERROR", "SENSOR_DEGRADATION"])

        elif fault_type == "communication_loss" or fault_type == "communication":
            # Communication subsystem anomaly
            if "fault_flags" not in telemetry:
                telemetry["fault_flags"] = []
            telemetry["fault_flags"].append("COMMUNICATION_LOSS")
            telemetry["communication_status"] = "DEGRADED"

        elif fault_type == "solar_panel_degradation":
            # Solar panel efficiency drop
            efficiency_drop = params.get("efficiency_drop", 0.8)
            if "power_system" in telemetry and "solar_flux_w_m2" in telemetry["power_system"]:
                telemetry["power_system"]["solar_flux_w_m2"] *= efficiency_drop

        else:
            # Generic fault - just mark it
            logger.warning(f"Unknown fault type applied: {fault_type}")

        telemetry["fault_injected"] = fault_type
        telemetry["fault_timestamp"] = datetime.utcnow().isoformat()
        return telemetry
    
    def get_telemetry_history(
        self, 
        satellite_id: str, 
        count: int = 100
    ) -> List[Dict]:
        """Get historical telemetry data"""
        if satellite_id not in self.telemetry_history:
            return []
        return self.telemetry_history[satellite_id][-count:]
    
    def calculate_health_score(self, satellite_id: str) -> float:
        """Calculate overall satellite health score (0-100)"""
        if satellite_id not in self.batteries:
            return 100.0
        
        battery = self.batteries[satellite_id]
        
        # Weighted health factors
        soh_weight = 0.4
        soc_weight = 0.3
        temp_weight = 0.3
        
        soh_score = battery.soh
        
        # Get latest telemetry for SOC and temp
        history = self.telemetry_history.get(satellite_id, [])
        if history:
            latest = history[-1]
            soc = latest["power_system"]["battery_soc_percent"]
            temp = latest["thermal"]["battery_temp_c"]
            
            # SOC score (optimal is 30-80%)
            if 30 <= soc <= 80:
                soc_score = 100
            else:
                soc_score = 100 - abs(55 - soc)
            
            # Temp score (optimal is 10-30C)
            if 10 <= temp <= 30:
                temp_score = 100
            else:
                temp_score = max(0, 100 - abs(20 - temp) * 2)
        else:
            soc_score = 100
            temp_score = 100
        
        health_score = (
            soh_score * soh_weight +
            soc_score * soc_weight +
            temp_score * temp_weight
        )
        
        # Apply fault penalty
        if satellite_id in self.fault_injections:
            health_score *= 0.5
        
        return max(0, min(100, health_score))
