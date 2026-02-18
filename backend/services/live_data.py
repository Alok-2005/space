"""
Live Data Ingestion Service for ASTRARAKSHAK
Fetches real-time data from CelesTrak and NOAA SWPC
"""
import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from dataclasses import dataclass
import json


@dataclass
class TLEData:
    """Two-Line Element data from CelesTrak"""
    satellite_name: str
    catalog_number: int
    classification: str
    line1: str
    line2: str
    epoch: datetime
    fetched_at: datetime


@dataclass
class SpaceWeatherData:
    """NOAA Space Weather data"""
    timestamp: datetime
    kp_index: float
    solar_wind_speed: float  # km/s
    solar_wind_density: float  # protons/cm³
    magnetic_field_bz: float  # nT
    alert_level: str  # 'calm', 'moderate', 'storm', 'severe'


class LiveDataManager:
    """
    Manages live data feeds from CelesTrak and NOAA
    Single session stays open for all requests
    """
    
    # CelesTrak API
    CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php"
    
    # NOAA SWPC API products (List of lists format)
    NOAA_BASE = "https://services.swpc.noaa.gov"
    NOAA_KINDEX_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
    NOAA_SOLAR_WIND_URL = "https://services.swpc.noaa.gov/products/solar-wind/plasma-5-minute.json"
    NOAA_MAGNETIC_URL = "https://services.swpc.noaa.gov/products/solar-wind/mag-5-minute.json"
    
    def __init__(self, catalog_id: int = 25544):
        self.catalog_id = catalog_id
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Cached data
        self.tle_data: Optional[TLEData] = None
        self.space_weather: Optional[SpaceWeatherData] = None
        
        # State
        self._running = False
        self._tle_task = None
        self._weather_task = None
        self._stress_override = None # Manual stress override for demos
        
    async def start(self):
        """Initialize session and start background polling"""
        if self._running:
            return
            
        # Create persistent session
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'ASTRARAKSHAK/1.0'}
        )
        
        self._running = True
        
        # Initial fetch
        print("🔄 Fetching initial data...")
        await self._fetch_tle()
        await self._fetch_weather()
        
        # Start background polling
        self._tle_task = asyncio.create_task(self._tle_polling_loop())
        self._weather_task = asyncio.create_task(self._weather_polling_loop())
        
        print("✅ Live Data Manager started")
        
    async def stop(self):
        """Stop polling and close session"""
        self._running = False
        
        if self._tle_task:
            self._tle_task.cancel()
            try:
                await self._tle_task
            except asyncio.CancelledError:
                pass
                
        if self._weather_task:
            self._weather_task.cancel()
            try:
                await self._weather_task
            except asyncio.CancelledError:
                pass
        
        if self.session:
            await self.session.close()
            self.session = None
            
        print("🛑 Live Data Manager stopped")
    
    async def _tle_polling_loop(self):
        """Poll CelesTrak every 60 seconds"""
        while self._running:
            await asyncio.sleep(60)
            try:
                await self._fetch_tle()
            except Exception as e:
                print(f"⚠️ TLE polling error: {e}")
    
    async def _weather_polling_loop(self):
        """Poll NOAA every 60 seconds"""
        while self._running:
            await asyncio.sleep(60)
            try:
                await self._fetch_weather()
            except Exception as e:
                print(f"⚠️ Weather polling error: {e}")
    
    async def _fetch_tle(self):
        """Fetch TLE from CelesTrak API in TLE format"""
        if not self.session:
            return
            
        url = f"{self.CELESTRAK_URL}?CATNR={self.catalog_id}&FORMAT=TLE"
        
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    text = await response.text()
                    lines = [line.strip() for line in text.split('\n') if line.strip()]
                    
                    if len(lines) >= 3:
                        # Format is Name, Line 1, Line 2
                        self.tle_data = TLEData(
                            satellite_name=lines[0],
                            catalog_number=self.catalog_id,
                            classification='U',
                            line1=lines[1],
                            line2=lines[2],
                            epoch=datetime.utcnow(),
                            fetched_at=datetime.utcnow()
                        )
                        print(f"✅ CelesTrak: {self.tle_data.satellite_name} TLE Ingested")
                    else:
                        print(f"⚠️ CelesTrak: Malformed TLE response for CATID {self.catalog_id}")
                else:
                    print(f"⚠️ CelesTrak API error: HTTP {response.status}")
                    
        except asyncio.TimeoutError:
            print("⚠️ CelesTrak API timeout")
        except Exception as e:
            print(f"⚠️ CelesTrak error: {e}")
    
    async def _fetch_weather(self):
        """Fetch space weather from NOAA APIs"""
        if not self.session:
            return
            
        try:
            # Fetch all NOAA data in parallel
            kp_task = self._fetch_kp_index()
            wind_task = self._fetch_solar_wind()
            mag_task = self._fetch_magnetic_field()
            
            kp_data, wind_data, mag_data = await asyncio.gather(
                kp_task, wind_task, mag_task, return_exceptions=True
            )
            
            # Handle exceptions
            if isinstance(kp_data, Exception):
                print(f"⚠️ K-index error: {kp_data}")
                kp_data = None
            if isinstance(wind_data, Exception):
                print(f"⚠️ Solar wind error: {wind_data}")
                wind_data = None
            if isinstance(mag_data, Exception):
                mag_data = None
            
            # Build space weather data
            # Check if we got valid data back (not exceptions or None)
            kp_val = kp_data if isinstance(kp_data, dict) else None
            wind_val = wind_data if isinstance(wind_data, dict) else None
            mag_val = mag_data if isinstance(mag_data, dict) else None

            if kp_val:
                kp = kp_val.get('kp_index', 0.0)
                wind_speed = wind_val.get('wind_speed', 400.0) if wind_val else 400.0
                
                # Determine alert level
                if kp >= 9 or wind_speed > 700:
                    alert_level = 'severe'
                elif kp >= 7 or wind_speed > 600:
                    alert_level = 'storm'
                elif kp >= 5 or wind_speed > 500:
                    alert_level = 'moderate'
                else:
                    alert_level = 'calm'
                
                self.space_weather = SpaceWeatherData(
                    timestamp=datetime.utcnow(),
                    kp_index=kp,
                    solar_wind_speed=wind_speed,
                    solar_wind_density=wind_val.get('wind_density', 5.0) if wind_val else 5.0,
                    magnetic_field_bz=mag_val.get('bz', 0.0) if mag_val else 0.0,
                    alert_level=alert_level
                )
                
                print(f"✅ NOAA: Kp={kp:.1f}, Wind={wind_speed:.0f} km/s, Alert={alert_level}")
                
                if kp > 5:
                    print(f"🚨 ENVIRONMENTAL STRESS ALERT!")
            else:
                print("⚠️ NOAA: Could not fetch K-index")
                
        except Exception as e:
            print(f"⚠️ Weather fetch error: {e}")
    
    async def _fetch_kp_index(self) -> Optional[Dict]:
        """Fetch K-index from NOAA"""
        try:
            async with self.session.get(self.NOAA_KINDEX_URL) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 1: # Header + at least one data row
                        try:
                            # NOAA products format: [headers, [data], [data], ...]
                            # K-index: 0:time_tag, 1:Kp, 2:a_running, 3:station_count
                            latest = data[-1]
                            kp_raw = latest[1]
                            kp_index = float(kp_raw) if kp_raw != '' else 0.0
                            
                            return {
                                'timestamp': latest[0],
                                'kp_index': kp_index
                            }
                        except (ValueError, TypeError, IndexError):
                            return None
        except Exception as e:
            print(f"⚠️ K-index fetch: {e}")
        return None
    
    async def _fetch_solar_wind(self) -> Optional[Dict]:
        """Fetch solar wind from NOAA"""
        try:
            async with self.session.get(self.NOAA_SOLAR_WIND_URL) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 1:
                        try:
                            # Solar Wind: 0:time_tag, 1:density, 2:speed, 3:temperature
                            latest = data[-1]
                            return {
                                'timestamp': latest[0],
                                'wind_speed': float(latest[2]) if latest[2] != '' else 400.0,
                                'wind_density': float(latest[1]) if latest[1] != '' else 5.0,
                                'temperature': float(latest[3]) if latest[3] != '' else 0.0
                            }
                        except (ValueError, TypeError, IndexError):
                            return None
        except Exception as e:
            print(f"⚠️ Solar wind fetch: {e}")
        return None
    
    async def _fetch_magnetic_field(self) -> Optional[Dict]:
        """Fetch magnetic field from NOAA"""
        try:
            async with self.session.get(self.NOAA_MAGNETIC_URL) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 1:
                        try:
                            # Magnetic Field: 0:time_tag, 1:bx, 2:by, 3:bz, ... 6:bt
                            latest = data[-1]
                            return {
                                'timestamp': latest[0],
                                'bz': float(latest[3]) if latest[3] != '' else 0.0,
                                'bt': float(latest[6]) if latest[6] != '' else 0.0
                            }
                        except (ValueError, TypeError, IndexError):
                            return None
        except Exception as e:
            print(f"⚠️ Magnetic field fetch: {e}")
        return None
    
    def get_current_tle(self) -> Optional[TLEData]:
        """Get cached TLE data"""
        return self.tle_data
    
    def get_current_weather(self) -> Optional[SpaceWeatherData]:
        """Get cached space weather"""
        return self.space_weather
    
    def get_environmental_stress_factor(self) -> float:
        """Calculate stress factor based on real NOAA data or demo override"""
        if self._stress_override is not None:
            return self._stress_override
            
        if not self.space_weather:
            return 1.0
        
        kp = self.space_weather.kp_index
        
        if kp >= 9:
            return 2.0
        elif kp >= 7:
            return 1.6
        elif kp >= 5:
            return 1.3
        else:
            return 1.0

    def set_stress_override(self, factor: Optional[float]):
        """Inject manual stress for demo purposes (e.g., 2.0 for Solar Flare)"""
        print(f"🛠️  LiveDataManager: Stress override set to {factor}")
        self._stress_override = factor


# Test function
async def test_live_data():
    """Test the live data fetch"""
    manager = LiveDataManager(catalog_id=25544)  # ISS
    await manager.start()
    
    # Wait for data
    await asyncio.sleep(5)
    
    tle = manager.get_current_tle()
    weather = manager.get_current_weather()
    
    if tle:
        print(f"\n📡 SATELLITE: {tle.satellite_name}")
        print(f"   Catalog ID: {tle.catalog_number}")
        print(f"   TLE Line 1: {tle.line1[:50]}...")
        print(f"   TLE Line 2: {tle.line2[:50]}...")
    
    if weather:
        print(f"\n🌞 SPACE WEATHER:")
        print(f"   Kp Index: {weather.kp_index}")
        print(f"   Solar Wind: {weather.solar_wind_speed} km/s")
        print(f"   Alert Level: {weather.alert_level}")
        print(f"   Stress Factor: {manager.get_environmental_stress_factor()}")
    
    await manager.stop()


if __name__ == "__main__":
    asyncio.run(test_live_data())