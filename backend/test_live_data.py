"""
Test script to verify live data fetching from CelesTrak and NOAA
Run this to test if APIs are accessible
"""
import asyncio
import sys
sys.path.insert(0, '.')

from services.live_data import LiveDataManager


async def test_apis():
    print("=" * 60)
    print("TESTING LIVE DATA APIS")
    print("=" * 60)
    
    manager = LiveDataManager(catalog_id=25544)  # ISS
    
    print("\n📡 Starting live data manager...")
    await manager.start()
    
    # Wait for initial fetch
    print("⏳ Waiting for data...")
    await asyncio.sleep(5)
    
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    
    # Check TLE
    tle = manager.get_current_tle()
    if tle:
        print(f"\n✅ CelesTrak TLE:")
        print(f"   Satellite: {tle.satellite_name}")
        print(f"   Catalog ID: {tle.catalog_number}")
        print(f"   Epoch: {tle.epoch}")
        print(f"   Line 1: {tle.line1[:60]}...")
        print(f"   Line 2: {tle.line2[:60]}...")
    else:
        print("\n❌ CelesTrak TLE: NOT FETCHED")
    
    # Check Weather
    weather = manager.get_current_weather()
    if weather:
        print(f"\n✅ NOAA Space Weather:")
        print(f"   Kp Index: {weather.kp_index}")
        print(f"   Solar Wind Speed: {weather.solar_wind_speed} km/s")
        print(f"   Solar Wind Density: {weather.solar_wind_density} p/cm³")
        print(f"   Magnetic Field Bz: {weather.magnetic_field_bz} nT")
        print(f"   Alert Level: {weather.alert_level}")
        print(f"   Stress Factor: {manager.get_environmental_stress_factor()}")
    else:
        print("\n❌ NOAA Space Weather: NOT FETCHED")
    
    await manager.stop()
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_apis())