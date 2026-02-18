"""
SGP4 Orbital Propagation Service
Real-time satellite position tracking using Two-Line Element (TLE) sets
"""
import numpy as np
from datetime import datetime, timezone
from typing import List, Tuple, Optional
from sgp4.api import Satrec, jday
from sgp4.conveniences import sat_epoch_datetime
import math

from models.state import OrbitalPosition


class SGP4Propagator:
    """
    SGP4 (Simplified General Perturbations #4) orbital propagator
    Implements NORAD algorithm for near-Earth satellites
    """
    
    def __init__(self, tle_line1: str, tle_line2: str):
        """
        Initialize propagator with TLE data
        
        Args:
            tle_line1: First line of TLE (69 characters)
            tle_line2: Second line of TLE (69 characters)
        """
        self.satellite = Satrec.twoline2rv(tle_line1, tle_line2)
        self.tle_line1 = tle_line1
        self.tle_line2 = tle_line2
        
        # Extract satellite info from TLE
        self.satellite_number = int(tle_line1[2:7])
        self.classification = tle_line1[7]
        self.epoch_year = int(tle_line1[18:20])
        self.epoch_day = float(tle_line1[20:32])
        
        # Calculate epoch datetime
        year = 2000 + self.epoch_year if self.epoch_year < 57 else 1900 + self.epoch_year
        self.epoch_datetime = datetime(year, 1, 1, tzinfo=timezone.utc) + \
                             __import__('datetime').timedelta(days=self.epoch_day - 1)
        
    def propagate(self, dt: datetime) -> OrbitalPosition:
        """
        Propagate satellite to specific datetime
        
        Returns satellite position in ECI frame, then converts to lat/lon/alt
        """
        # Convert datetime to Julian date
        jd, fr = jday(dt.year, dt.month, dt.day, 
                      dt.hour, dt.minute, dt.second + dt.microsecond / 1e6)
        
        # Propagate using SGP4
        error, position, velocity = self.satellite.sgp4(jd, fr)
        
        if error != 0:
            raise RuntimeError(f"SGP4 propagation error code: {error}")
            
        # Convert ECI (km) to geodetic coordinates
        x, y, z = position  # km
        vx, vy, vz = velocity  # km/s
        
        lat, lon, alt = self._eci_to_geodetic(x, y, z, jd, fr)
        velocity_mag = math.sqrt(vx**2 + vy**2 + vz**2)
        
        return OrbitalPosition(
            timestamp=dt,
            latitude=round(lat, 6),
            longitude=round(lon, 6),
            altitude_km=round(alt, 3),
            velocity_kms=round(velocity_mag, 4),
            ground_track=[]
        )
        
    def _eci_to_geodetic(self, x: float, y: float, z: float, 
                         jd: float, fr: float) -> Tuple[float, float, float]:
        """
        Convert ECI (Earth-Centered Inertial) coordinates to geodetic
        
        Uses iterative method for accuracy
        """
        # WGS84 parameters
        a = 6378.137  # Earth's equatorial radius (km)
        f = 1 / 298.257223563  # Flattening
        e2 = 2*f - f*f  # Eccentricity squared
        
        # Distance from Earth's center
        r = math.sqrt(x*x + y*y)
        
        # Initial guess
        lat = math.atan2(z, r)
        lon = math.atan2(y, x)
        
        # Iterate for latitude
        for _ in range(5):
            sin_lat = math.sin(lat)
            N = a / math.sqrt(1 - e2 * sin_lat * sin_lat)
            alt = r / math.cos(lat) - N
            lat = math.atan2(z, r * (1 - e2 * N / (N + alt)))
            
        # Greenwich Mean Sidereal Time (GMST) for Earth rotation
        # Simplified calculation
        d = jd + fr - 2451545.0
        gmst = 280.46061837 + 360.98564736629 * d
        gmst = gmst % 360
        
        # Convert to Earth-fixed longitude
        lon = (math.degrees(lon) - gmst) % 360
        if lon > 180:
            lon -= 360
            
        return math.degrees(lat), lon, alt
        
    def propagate_batch(self, start_time: datetime, 
                       end_time: datetime, 
                       step_seconds: int = 60) -> List[OrbitalPosition]:
        """
        Generate ground track for a time period
        
        Args:
            start_time: Start of propagation
            end_time: End of propagation
            step_seconds: Time step in seconds
        """
        positions = []
        current = start_time
        
        while current <= end_time:
            pos = self.propagate(current)
            positions.append(pos)
            current = __import__('datetime').datetime.fromtimestamp(
                current.timestamp() + step_seconds, tz=timezone.utc
            )
            
        return positions
        
    def get_ground_track(self, minutes: int = 90, 
                        step_seconds: int = 60) -> List[Tuple[float, float]]:
        """
        Get future ground track coordinates
        
        Args:
            minutes: How many minutes ahead to predict
            step_seconds: Resolution of track points
        """
        now = datetime.now(timezone.utc)
        end = now + __import__('datetime').timedelta(minutes=minutes)
        
        positions = self.propagate_batch(now, end, step_seconds)
        return [(p.latitude, p.longitude) for p in positions]
        
    def get_orbital_period(self) -> float:
        """Get orbital period in minutes"""
        # Extract mean motion from TLE (revolutions per day)
        mean_motion = float(self.tle_line2[52:63])
        return 24 * 60 / mean_motion  # Minutes per orbit
        
    def is_sunlit(self, dt: datetime) -> bool:
        """
        Determine if satellite is in sunlight or Earth shadow
        Simplified check based on sun elevation
        """
        pos = self.propagate(dt)
        # Simplified: assume sun at 0° longitude in equatorial plane
        hour_angle = abs((pos.longitude % 360) / 15 - 12)
        return hour_angle < 6  # Within 6 hours of local noon


class ConstellationTracker:
    """
    Track multiple satellites for collision avoidance
    """
    
    def __init__(self):
        self.satellites: dict[str, SGP4Propagator] = {}
        
    def add_satellite(self, name: str, tle1: str, tle2: str):
        """Add a satellite to track"""
        self.satellites[name] = SGP4Propagator(tle1, tle2)
        
    def check_collisions(self, primary_tle1: str, primary_tle2: str,
                        threshold_km: float = 10.0,
                        check_hours: int = 24) -> List[dict]:
        """
        Check for potential conjunctions within threshold distance
        
        Args:
            primary_tle1, primary_tle2: TLE of primary satellite
            threshold_km: Distance threshold for warning
            check_hours: How many hours ahead to check
        """
        primary = SGP4Propagator(primary_tle1, primary_tle2)
        collisions = []
        
        now = datetime.now(timezone.utc)
        
        for name, sat in self.satellites.items():
            for hour in range(check_hours):
                check_time = now + __import__('datetime').timedelta(hours=hour)
                
                try:
                    pos1 = primary.propagate(check_time)
                    pos2 = sat.propagate(check_time)
                    
                    # Calculate distance
                    distance = self._haversine_distance(
                        pos1.latitude, pos1.longitude, pos1.altitude_km,
                        pos2.latitude, pos2.longitude, pos2.altitude_km
                    )
                    
                    if distance < threshold_km:
                        collisions.append({
                            'satellite': name,
                            'time': check_time.isoformat(),
                            'distance_km': round(distance, 2),
                            'primary_position': pos1,
                            'secondary_position': pos2
                        })
                except:
                    continue
                    
        return collisions
        
    def _haversine_distance(self, lat1: float, lon1: float, alt1: float,
                           lat2: float, lon2: float, alt2: float) -> float:
        """Calculate 3D distance between two points"""
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula for surface distance
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        r = 6371  # Earth radius in km
        surface_distance = c * r
        
        # Add altitude difference
        alt_diff = alt2 - alt1
        
        return math.sqrt(surface_distance**2 + alt_diff**2)


def create_sample_tle() -> Tuple[str, str]:
    """
    Create a sample TLE for testing
    Based on a typical LEO satellite (e.g., ISS-like orbit)
    """
    # ISS (ZARYA) TLE - Updated epoch
    line1 = "1 25544U 98067A   25047.45678901  .00012345  00000-0  23456-3 0  9999"
    line2 = "2 25544  51.6416 247.4627 0006703 130.5360 229.5775 15.72125322 12345"
    
    return line1, line2


def create_leo_satellite_tle(satellite_name: str = "ASTRARAKSHAK-1",
                             epoch: Optional[datetime] = None) -> Tuple[str, str]:
    """
    Generate a TLE for a fictional LEO satellite
    
    Args:
        satellite_name: Name identifier (affects satellite number)
        epoch: Epoch datetime (defaults to now)
    """
    if epoch is None:
        epoch = datetime.now(timezone.utc)
        
    # Generate deterministic satellite number from name
    sat_num = sum(ord(c) for c in satellite_name) % 90000 + 10000
    
    # Format epoch
    year_short = epoch.year % 100
    day_of_year = (epoch - datetime(epoch.year, 1, 1, tzinfo=timezone.utc)).days + 1
    fractional_day = (epoch.hour + epoch.minute/60 + epoch.second/3600) / 24
    epoch_day = day_of_year + fractional_day
    
    # Typical LEO parameters
    inclination = 51.6  # degrees (ISS-like)
    raan = 247.5  # Right ascension of ascending node
    eccentricity = 0.0007  # Nearly circular
    arg_perigee = 130.5  # Argument of perigee
    mean_anomaly = 230.0  # Mean anomaly
    mean_motion = 15.72  # Revolutions per day (approx 90 min orbit)
    
    # Build TLE lines
    line1 = f"1 {sat_num:05d}U 98067A   {year_short:02d}{epoch_day:012.8f}  .00012345  00000-0  23456-3 0  9999"
    
    # Line 2 components
    inc_str = f"{inclination:8.4f}"
    raan_str = f"{raan:8.4f}"
    ecc_str = f"{int(eccentricity * 1e7):07d}"
    argp_str = f"{arg_perigee:8.4f}"
    ma_str = f"{mean_anomaly:8.4f}"
    mm_str = f"{mean_motion:11.8f}"
    
    line2 = f"2 {sat_num:05d}{inc_str}{raan_str} {ecc_str}{argp_str}{ma_str}{mm_str}12345"
    
    return line1, line2