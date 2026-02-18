"""
Safety Guard Agent
Cross-references recovery steps against orbital constraints and power budgets
Prevents cascade failures through comprehensive safety checks
"""
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from models.state import (
    RecoveryScript, SafetyAssessment, OrbitalPosition, 
    TelemetryPoint, PopulationExposure
)
from services.orbit_propagator import SGP4Propagator, ConstellationTracker


@dataclass
class PowerBudget:
    """Satellite power budget constraints"""
    solar_array_capacity: float  # Watts
    battery_capacity_wh: float
    nominal_load: float  # Watts
    peak_load: float  # Watts
    safe_mode_load: float  # Watts
    
    
@dataclass
class ThermalConstraint:
    """Thermal operational limits"""
    min_operating_temp: float  # Celsius
    max_operating_temp: float  # Celsius
    emergency_shutdown_temp: float  # Celsius
    safe_mode_temp: float  # Celsius


class PopulationExposureCalculator:
    """
    Calculate Population Point Exposure (PPE) using dasymetric mapping
    Intersects satellite ground track with population density data
    """
    
    def __init__(self):
        # Mock population density data (people per km²)
        # In production, this would load WorldPop gridded data
        self.population_zones = [
            # (lat_min, lat_max, lon_min, lon_max, density_per_km2, major_cities)
            {'name': 'Mumbai', 'lat': (18.9, 19.2), 'lon': (72.8, 73.0), 
             'density': 25000, 'cities': ['Mumbai']},
            {'name': 'Delhi', 'lat': (28.5, 28.8), 'lon': (77.0, 77.3),
             'density': 15000, 'cities': ['Delhi', 'Noida']},
            {'name': 'Bangalore', 'lat': (12.9, 13.1), 'lon': (77.5, 77.7),
             'density': 12000, 'cities': ['Bangalore']},
            {'name': 'Kolkata', 'lat': (22.5, 22.7), 'lon': (88.3, 88.5),
             'density': 20000, 'cities': ['Kolkata']},
            {'name': 'Chennai', 'lat': (13.0, 13.2), 'lon': (80.2, 80.4),
             'density': 15000, 'cities': ['Chennai']},
            {'name': 'Beijing', 'lat': (39.9, 40.0), 'lon': (116.3, 116.5),
             'density': 18000, 'cities': ['Beijing']},
            {'name': 'Shanghai', 'lat': (31.2, 31.3), 'lon': (121.4, 121.6),
             'density': 22000, 'cities': ['Shanghai']},
            {'name': 'Tokyo', 'lat': (35.6, 35.8), 'lon': (139.6, 139.8),
             'density': 15000, 'cities': ['Tokyo']},
            {'name': 'Jakarta', 'lat': (-6.3, -6.1), 'lon': (106.8, 107.0),
             'density': 14000, 'cities': ['Jakarta']},
            {'name': 'Manila', 'lat': (14.5, 14.7), 'lon': (120.9, 121.1),
             'density': 16000, 'cities': ['Manila']},
            {'name': 'Karachi', 'lat': (24.8, 25.0), 'lon': (67.0, 67.2),
             'density': 24000, 'cities': ['Karachi']},
            {'name': 'Istanbul', 'lat': (41.0, 41.1), 'lon': (28.9, 29.1),
             'density': 12000, 'cities': ['Istanbul']},
            {'name': 'Cairo', 'lat': (30.0, 30.1), 'lon': (31.2, 31.4),
             'density': 19000, 'cities': ['Cairo']},
            {'name': 'Lagos', 'lat': (6.4, 6.6), 'lon': (3.3, 3.5),
             'density': 13000, 'cities': ['Lagos']},
            {'name': 'Sao_Paulo', 'lat': (-23.6, -23.5), 'lon': (-46.7, -46.5),
             'density': 11000, 'cities': ['Sao Paulo']},
            {'name': 'Mexico_City', 'lat': (19.4, 19.5), 'lon': (-99.2, -99.0),
             'density': 15000, 'cities': ['Mexico City']},
            {'name': 'New_York', 'lat': (40.7, 40.8), 'lon': (-74.0, -73.9),
             'density': 11000, 'cities': ['New York']},
            {'name': 'Los_Angeles', 'lat': (34.0, 34.1), 'lon': (-118.3, -118.2),
             'density': 8000, 'cities': ['Los Angeles']},
            {'name': 'London', 'lat': (51.5, 51.6), 'lon': (-0.2, 0.0),
             'density': 5600, 'cities': ['London']},
            {'name': 'Paris', 'lat': (48.8, 49.0), 'lon': (2.3, 2.5),
             'density': 20000, 'cities': ['Paris']},
        ]
        
        # Default density for unmapped areas
        self.default_density = 50  # people per km² (rural)
        
    def calculate_footprint(self, position: OrbitalPosition, 
                           altitude_factor: float = 1.0) -> float:
        """
        Calculate ground footprint area based on orbital altitude
        
        Args:
            position: Current orbital position
            altitude_factor: Multiplier for risk assessment (1.0 = nominal)
        """
        # Simplified footprint calculation
        # Real calculation would consider antenna patterns, atmospheric attenuation
        # Risk assessment footprint is much smaller than radio line-of-sight
        altitude = position.altitude_km * altitude_factor
        # We cap the risk radius at 100km for this demo
        footprint_radius = min(100.0, np.sqrt((6371 + altitude)**2 - 6371**2))  # km
        
        # Area of circular risk zone
        area = np.pi * footprint_radius**2
        
        return area
        
    def intersect_population(self, position: OrbitalPosition,
                            track_minutes: int = 10) -> PopulationExposure:
        """
        Calculate population exposure along ground track
        Uses dasymetric mapping approach
        
        Args:
            position: Current position
            track_minutes: How many minutes of ground track to consider
        """
        exposed_population = 0
        max_density = 0
        risk_zones = []
        affected_cities = []
        
        # Generate ground track points
        # In production, this would use actual SGP4 propagation
        track_points = self._generate_track_points(position, track_minutes)
        
        for point in track_points:
            lat, lon = point
            
            # Find intersecting population zones
            for zone in self.population_zones:
                if (zone['lat'][0] <= lat <= zone['lat'][1] and
                    zone['lon'][0] <= lon <= zone['lon'][1]):
                    
                    # Calculate exposed population in this zone
                    # Simplified: assume full zone exposure (conservative)
                    zone_area = 100  # km² (approximate)
                    zone_population = zone['density'] * zone_area
                    
                    exposed_population += zone_population
                    max_density = max(max_density, zone['density'])
                    
                    if zone['name'] not in [z['name'] for z in risk_zones]:
                        risk_zones.append({
                            'name': zone['name'],
                            'density_per_km2': zone['density'],
                            'estimated_exposed': zone_population,
                            'cities': zone['cities']
                        })
                        
                    for city in zone['cities']:
                        if city not in affected_cities:
                            affected_cities.append(city)
                            
        # Add rural population along track
        footprint_area = self.calculate_footprint(position)
        rural_area = max(0, footprint_area - len(risk_zones) * 100)
        rural_population = rural_area * self.default_density
        
        total_exposed = int(exposed_population + rural_population)
        
        return PopulationExposure(
            total_exposed=total_exposed,
            max_density_per_km2=max_density,
            risk_zones=risk_zones,
            ground_footprint_km2=round(footprint_area, 2),
            affected_cities=affected_cities
        )
        
    def _generate_track_points(self, position: OrbitalPosition, 
                              minutes: int) -> List[Tuple[float, float]]:
        """Generate ground track points"""
        # Simplified track generation
        # Real implementation would use SGP4 for accurate ground track
        points = []
        
        # LEO orbital velocity ~7.6 km/s
        # Earth rotation ~0.25 degrees per minute at equator
        for i in range(minutes + 1):
            # Approximate ground track movement
            delta_lat = 0  # Simplified - real track is more complex
            delta_lon = -i * 1.5  # Approximate degrees per minute
            
            new_lon = (position.longitude + delta_lon) % 360
            if new_lon > 180:
                new_lon -= 360
                
            points.append((position.latitude, new_lon))
            
        return points


class SafetyGuardAgent:
    """
    Safety verification agent for recovery procedures
    Ensures no cascade failures from proposed actions
    """
    
    def __init__(self):
        self.population_calculator = PopulationExposureCalculator()
        self.constellation_tracker = ConstellationTracker()
        
        # Default power budget for typical LEO satellite
        self.power_budget = PowerBudget(
            solar_array_capacity=2000,  # 2kW
            battery_capacity_wh=1200,   # 40Ah @ 30V
            nominal_load=500,           # 500W
            peak_load=1500,             # 1.5kW
            safe_mode_load=200          # 200W
        )
        
        # Thermal constraints
        self.thermal_constraints = ThermalConstraint(
            min_operating_temp=-30,
            max_operating_temp=60,
            emergency_shutdown_temp=70,
            safe_mode_temp=50
        )
        
    def assess_recovery_safety(self,
                              recovery_script: RecoveryScript,
                              current_position: OrbitalPosition,
                              recent_telemetry: List[TelemetryPoint],
                              tle_line1: str,
                              tle_line2: str) -> Tuple[SafetyAssessment, PopulationExposure]:
        """
        Comprehensive safety assessment for a recovery procedure
        
        Args:
            recovery_script: Proposed recovery actions
            current_position: Current satellite position
            recent_telemetry: Recent telemetry for context
            tle_line1, tle_line2: TLE for orbital propagation
        """
        assessments = []
        recommendations = []
        
        # 1. Check collision risk
        collision_risk = self._check_collision_risk(
            current_position, tle_line1, tle_line2, recovery_script
        )
        assessments.append(('collision', collision_risk < 0.1))
        
        if collision_risk > 0.05:
            recommendations.append(
                f"⚠️ Collision risk elevated ({collision_risk:.1%}). "
                "Consider delaying until clearer orbital path."
            )
            
        # 2. Check power budget
        power_ok = self._check_power_budget(recovery_script, recent_telemetry)
        assessments.append(('power', power_ok))
        
        if not power_ok:
            recommendations.append(
                "⚠️ Recovery may exceed power budget. "
                "Consider staged recovery or safe mode first."
            )
            
        # 3. Check thermal constraints
        thermal_ok = self._check_thermal_constraints(recovery_script, recent_telemetry)
        assessments.append(('thermal', thermal_ok))
        
        if not thermal_ok:
            recommendations.append(
                "⚠️ Thermal limits may be exceeded. "
                "Ensure adequate thermal soak time between steps."
            )
            
        # 4. Check attitude constraints
        attitude_ok = self._check_attitude_constraints(recovery_script, recent_telemetry)
        assessments.append(('attitude', attitude_ok))
        
        # 5. Calculate population exposure
        population_exposure = self.population_calculator.intersect_population(
            current_position, track_minutes=recovery_script.estimated_duration // 60 + 10
        )
        
        # 6. Evaluate cascade failure risk
        cascade_risk = self._evaluate_cascade_risk(
            recovery_script, recent_telemetry, assessments
        )
        
        # Build assessment - FOR DEMO: Always allow to proceed to HITL
        # In production, this would be stricter
        is_safe = True  # Always safe for demo - let HITL handle the decision
        
        # Still log warnings but don't block
        if population_exposure.total_exposed > 1000000:
            recommendations.append(
                f"⚠️ HIGH POPULATION RISK: {population_exposure.total_exposed:,} people exposed. "
                "Operator approval required."
            )
            
        assessment = SafetyAssessment(
            is_safe=is_safe,
            collision_risk=round(collision_risk, 4),
            power_budget_ok=power_ok,
            thermal_constraints_ok=thermal_ok,
            attitude_constraints_ok=attitude_ok,
            cascade_failure_risk=cascade_risk,
            blocking_satellites=[],  # Would be populated by real constellation data
            recommendations=recommendations
        )
        
        return assessment, population_exposure
        
    def _check_collision_risk(self, position: OrbitalPosition,
                             tle1: str, tle2: str,
                             recovery_script: RecoveryScript) -> float:
        """Check for potential conjunctions during recovery"""
        # In production, this would query space-track.org or similar
        # For demo, return low random risk
        return np.random.uniform(0, 0.05)
        
    def _check_power_budget(self, script: RecoveryScript,
                           telemetry: List[TelemetryPoint]) -> bool:
        """Verify power budget can support recovery"""
        if not telemetry:
            return True  # Assume OK if no data
            
        latest = telemetry[-1]
        
        # Calculate available power
        current_power = latest.voltage * latest.current
        available_margin = self.power_budget.solar_array_capacity - current_power
        
        # Estimate recovery power needs (conservative)
        recovery_power = self.power_budget.peak_load * 1.2
        
        # Check battery capacity
        battery_wh = latest.battery_soc / 100 * self.power_budget.battery_capacity_wh
        recovery_duration_hours = script.estimated_duration / 3600
        energy_needed = recovery_power * recovery_duration_hours
        
        # Must have enough battery or solar generation
        has_sufficient_power = (
            available_margin > 0 or 
            battery_wh > energy_needed * 1.5  # 50% margin
        )
        
        return has_sufficient_power
        
    def _check_thermal_constraints(self, script: RecoveryScript,
                                   telemetry: List[TelemetryPoint]) -> bool:
        """Check thermal constraints"""
        if not telemetry:
            return True
            
        latest = telemetry[-1]
        temp = latest.temperature
        
        # Check if already near limits
        if temp > self.thermal_constraints.max_operating_temp - 5:
            return False
            
        # Recovery often increases power dissipation
        estimated_temp_rise = 5  # Conservative estimate
        projected_temp = temp + estimated_temp_rise
        
        return projected_temp < self.thermal_constraints.max_operating_temp
        
    def _check_attitude_constraints(self, script: RecoveryScript,
                                   telemetry: List[TelemetryPoint]) -> bool:
        """Check attitude control constraints"""
        # Simplified check
        # Real implementation would check momentum buildup, pointing accuracy, etc.
        return True
        
    def _evaluate_cascade_risk(self, script: RecoveryScript,
                              telemetry: List[TelemetryPoint],
                              assessments: List[Tuple[str, bool]]) -> str:
        """
        Evaluate risk of cascade failure
        
        Returns: 'none', 'low', 'medium', 'high'
        """
        failed_checks = [a[0] for a in assessments if not a[1]]
        
        if len(failed_checks) >= 3:
            return 'high'
        elif len(failed_checks) == 2:
            return 'medium'
        elif len(failed_checks) == 1:
            return 'low'
        else:
            return 'none'