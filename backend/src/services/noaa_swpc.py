"""
NOAA Space Weather Prediction Center (SWPC) Service
Monitors real-time space weather conditions and triggers radiation-induced fault scenarios
"""

import os
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import asyncio
import httpx

logger = logging.getLogger(__name__)

class SpaceWeatherConditions:
    """Represents current space weather conditions"""
    def __init__(self):
        self.timestamp: datetime = datetime.utcnow()
        self.kp_index: float = 0.0  # Planetary K-index
        self.solar_wind_speed: float = 400.0  # km/s
        self.solar_wind_density: float = 5.0  # p/cm³
        self.magnetic_field_bz: float = 0.0  # nT
        self.radiation_storm_level: int = 0  # 0-5 scale
        self.solar_flux: float = 70.0  # sfu
        self.alert_status: str = "normal"  # normal, watch, warning, alert
        
class NOAA_SWPC_Service:
    """
    Real-time space weather monitoring from NOAA SWPC
    Triggers radiation-induced fault scenarios when K-index > 5
    """
    
    def __init__(self, poll_interval_seconds: int = 300):  # 5 minutes default
        self.base_url = "https://services.swpc.noaa.gov"
        self.client = httpx.AsyncClient(timeout=30.0)
        self.poll_interval = poll_interval_seconds
        self.current_conditions: SpaceWeatherConditions = SpaceWeatherConditions()
        self._monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None
        self._fault_callbacks: List[Callable] = []
        self._last_fault_trigger: Optional[datetime] = None
        
    def register_fault_callback(self, callback: Callable):
        """Register callback to be called when radiation fault triggered"""
        self._fault_callbacks.append(callback)
        
    async def start_monitoring(self):
        """Start continuous space weather monitoring"""
        self._monitoring = True
        
        # Initial fetch
        await self._fetch_all_conditions()
        
        # Start monitoring loop
        self._monitor_task = asyncio.create_task(self._monitoring_loop())
        logger.info("NOAA SWPC monitoring started", 
                   poll_interval=self.poll_interval)
        
    async def stop_monitoring(self):
        """Stop monitoring loop"""
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
        logger.info("NOAA SWPC monitoring stopped")
        
    async def _monitoring_loop(self):
        """Background monitoring loop"""
        while self._monitoring:
            try:
                await self._fetch_all_conditions()
                await self._evaluate_fault_triggers()
                await asyncio.sleep(self.poll_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(60)
    
    async def _fetch_all_conditions(self):
        """Fetch all space weather parameters from NOAA"""
        try:
            # Fetch Kp index (planetary geomagnetic activity)
            await self._fetch_kp_index()
            
            # Fetch solar wind data
            await self._fetch_solar_wind()
            
            # Fetch radio flux
            await self._fetch_radio_flux()
            
            # Determine alert status
            self._update_alert_status()
            
            logger.debug("Space weather updated",
                        kp=self.current_conditions.kp_index,
                        wind_speed=self.current_conditions.solar_wind_speed,
                        alert=self.current_conditions.alert_status)
            
        except Exception as e:
            logger.error(f"Failed to fetch space weather: {e}")
    
    async def _fetch_kp_index(self):
        """Fetch current planetary K-index from NOAA"""
        try:
            # NOAA provides Kp as JSON
            response = await self.client.get(
                f"{self.base_url}/products/noaa-planetary-k-index-forecast.json"
            )
            
            if response.status_code == 200:
                data = response.json()
                # Get most recent Kp value
                if data and len(data) > 0:
                    # Data format: [timestamp, kp_value, ...]
                    latest = data[-1]
                    if len(latest) >= 2:
                        self.current_conditions.kp_index = float(latest[1])
                        self.current_conditions.timestamp = datetime.utcnow()
                        
        except Exception as e:
            logger.warning(f"Failed to fetch Kp index: {e}")
    
    async def _fetch_solar_wind(self):
        """Fetch current solar wind parameters"""
        try:
            # Solar wind data from ACE or DSCOVR satellite
            response = await self.client.get(
                f"{self.base_url}/products/solar-wind/mag-1-day.json"
            )
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    # Get most recent measurement
                    latest = data[-1]
                    # Format: [time_tag, density, speed, temperature]
                    if len(latest) >= 3:
                        self.current_conditions.solar_wind_density = float(latest[1]) if latest[1] else 5.0
                        self.current_conditions.solar_wind_speed = float(latest[2]) if latest[2] else 400.0
                        
        except Exception as e:
            logger.warning(f"Failed to fetch solar wind: {e}")
    
    async def _fetch_radio_flux(self):
        """Fetch 10.7 cm solar radio flux"""
        try:
            response = await self.client.get(
                f"{self.base_url}/json/goes/primary/integral-protons-plot-6-hour.json"
            )
            
            # Alternative endpoint for radio flux
            response = await self.client.get(
                f"{self.base_url}/products/solar-cycle-10-cm-flux.json"
            )
            
            if response.status_code == 200:
                # Parse flux data if available
                pass  # Simplified for demo
                
        except Exception as e:
            logger.warning(f"Failed to fetch radio flux: {e}")
    
    def _update_alert_status(self):
        """Update overall alert status based on conditions"""
        kp = self.current_conditions.kp_index
        
        if kp >= 7:
            self.current_conditions.alert_status = "alert"
        elif kp >= 5:
            self.current_conditions.alert_status = "warning"
        elif kp >= 4:
            self.current_conditions.alert_status = "watch"
        else:
            self.current_conditions.alert_status = "normal"
    
    async def _evaluate_fault_triggers(self):
        """
        Evaluate if current conditions should trigger radiation-induced fault
        K-index > 5 indicates G1 (Minor) or greater geomagnetic storm
        """
        if self.current_conditions.kp_index > 5:
            # Check cooldown period (don't trigger too frequently)
            if self._last_fault_trigger:
                time_since_last = datetime.utcnow() - self._last_fault_trigger
                if time_since_last < timedelta(minutes=30):
                    return  # Still in cooldown
            
            self._last_fault_trigger = datetime.utcnow()
            
            logger.warning(
                f"RADIATION-INDUCED FAULT SCENARIO TRIGGERED - Kp: {self.current_conditions.kp_index}, Wind: {self.current_conditions.solar_wind_speed}"
            )
            
            # Notify all registered callbacks
            for callback in self._fault_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(
                            fault_type="RADIATION_INDUCED",
                            severity="MAJOR" if self.current_conditions.kp_index > 7 else "MINOR",
                            space_weather=self.current_conditions
                        )
                    else:
                        callback(
                            fault_type="RADIATION_INDUCED",
                            severity="MAJOR" if self.current_conditions.kp_index > 7 else "MINOR",
                            space_weather=self.current_conditions
                        )
                except Exception as e:
                    logger.error(f"Fault callback failed: {e}")
    
    async def get_current_conditions(self) -> Dict[str, Any]:
        """Get current space weather conditions"""
        return {
            "timestamp": self.current_conditions.timestamp.isoformat(),
            "kp_index": self.current_conditions.kp_index,
            "solar_wind_speed_kms": self.current_conditions.solar_wind_speed,
            "solar_wind_density": self.current_conditions.solar_wind_density,
            "magnetic_field_bz_nt": self.current_conditions.magnetic_field_bz,
            "radiation_storm_level": self.current_conditions.radiation_storm_level,
            "alert_status": self.current_conditions.alert_status,
            "fault_scenario_active": self.current_conditions.kp_index > 5
        }
    
    async def get_geomagnetic_storm_scale(self) -> Dict[str, Any]:
        """Get NOAA geomagnetic storm scale (G-scale)"""
        kp = self.current_conditions.kp_index
        
        if kp >= 9:
            scale = "G5"
            description = "Extreme"
            effects = "Widespread voltage control problems, protective system trips"
        elif kp >= 8:
            scale = "G4"
            description = "Severe"
            effects = "Possible widespread voltage control problems"
        elif kp >= 7:
            scale = "G3"
            description = "Strong"
            effects = "Intermittent satellite navigation problems"
        elif kp >= 6:
            scale = "G2"
            description = "Moderate"
            effects = "High-latitude power systems may experience voltage alarms"
        elif kp >= 5:
            scale = "G1"
            description = "Minor"
            effects = "Weak power grid fluctuations can occur"
        else:
            scale = "G0"
            description = "None"
            effects = "No significant geomagnetic storm"
        
        return {
            "scale": scale,
            "description": description,
            "kp_index": kp,
            "effects": effects,
            "timestamp": self.current_conditions.timestamp.isoformat()
        }
    
    async def get_aurora_forecast(self) -> Dict[str, Any]:
        """Get aurora visibility forecast"""
        kp = self.current_conditions.kp_index
        
        # Aurora visibility roughly correlates with Kp
        if kp >= 7:
            visibility = "Visible at mid-latitudes (New York, Chicago)"
        elif kp >= 5:
            visibility = "Visible at northern US states border"
        elif kp >= 3:
            visibility = "Visible at high latitudes (Alaska, Canada)"
        else:
            visibility = "Limited to polar regions only"
        
        return {
            "kp_index": kp,
            "visibility": visibility,
            "timestamp": self.current_conditions.timestamp.isoformat()
        }
    
    def calculate_radiation_dose_rate(self) -> float:
        """
        Calculate estimated radiation dose rate based on space weather
        Simplified model for satellite health simulation
        """
        # Base radiation level
        base_dose = 0.1  # mGy/day (background in LEO)
        
        # Kp index effect
        kp_factor = 1.0 + (self.current_conditions.kp_index / 10.0)
        
        # Solar wind speed effect
        wind_factor = 1.0 + ((self.current_conditions.solar_wind_speed - 400) / 1000)
        
        return base_dose * kp_factor * wind_factor
    
    async def close(self):
        """Cleanup resources"""
        await self.stop_monitoring()
        await self.client.aclose()
