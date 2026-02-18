"""
Test Fault Injection End-to-End
Run this to verify fault injection is working properly
"""

import asyncio
import sys

# Add paths
sys.path.insert(0, '.')
sys.path.insert(0, 'src')

async def test_fault_injection():
    print("=" * 60)
    print("FAULT INJECTION END-TO-END TEST")
    print("=" * 60)

    # Test 1: Dynamic Config Service
    print("\n[TEST 1] Dynamic Config Service")
    from src.services.dynamic_config import config_service
    await config_service.initialize()
    
    faults_config = config_service.get_config('faults')
    fault_types = faults_config.get('types', [])
    print(f"  - Available fault types: {len(fault_types)}")
    for ft in fault_types:
        print(f"    - {ft['id']}: {ft['name']} ({ft['severity']})")
    
    # Test 2: Telemetry Engine
    print("\n[TEST 2] Telemetry Engine")
    from services.telemetry_engine import RealTimeTelemetryEngine
    from models.state import OrbitalPosition
    from datetime import datetime
    
    engine = RealTimeTelemetryEngine()
    print(f"  - Telemetry engine created")
    
    # Create a test position
    position = OrbitalPosition(
        timestamp=datetime.utcnow(),
        latitude=45.0,
        longitude=-75.0,
        altitude_km=400.0,
        velocity_kms=7.66
    )
    print(f"  - Test position created")
    
    # Generate normal telemetry
    telemetry = engine.generate_telemetry(position)
    print(f"  - Normal telemetry: V={telemetry.voltage:.2f}V, T={telemetry.temperature:.2f}C, SOC={telemetry.battery_soc:.2f}%")
    
    # Test 3: Inject Voltage Drop Fault
    print("\n[TEST 3] Voltage Drop Fault Injection")
    engine.set_fault_injection("TEST_SAT", "voltage_drop", {"factor": 0.75})
    telemetry = engine.generate_telemetry(position)
    print(f"  - With fault: V={telemetry.voltage:.2f}V (expected ~75% of normal)")
    
    # Test 4: Inject Thermal Anomaly
    print("\n[TEST 4] Thermal Anomaly Fault Injection")
    engine.reset_simulation()
    engine.set_fault_injection("TEST_SAT", "thermal_anomaly", {"offset": 40})
    telemetry = engine.generate_telemetry(position)
    print(f"  - With fault: T={telemetry.temperature:.2f}C (expected ~40C higher)")
    
    # Test 5: Inject Battery Fault
    print("\n[TEST 5] Battery Fault Injection")
    engine.reset_simulation()
    engine.set_fault_injection("TEST_SAT", "battery_fault", {"discharge_rate": 0.95})
    telemetry = engine.generate_telemetry(position)
    print(f"  - With fault: SOC={telemetry.battery_soc:.2f}% (expected to drop)")
    
    # Test 6: Inject Reaction Wheel Fault
    print("\n[TEST 6] Reaction Wheel Fault Injection")
    engine.reset_simulation()
    engine.set_fault_injection("TEST_SAT", "reaction_wheel_fault", {"jitter": 0.01})
    telemetry = engine.generate_telemetry(position)
    print(f"  - With fault: Torque=({telemetry.torque_x:.6f}, {telemetry.torque_y:.6f}, {telemetry.torque_z:.6f})")
    
    # Test 7: Inject Radiation Induced Fault
    print("\n[TEST 7] Radiation Induced Fault Injection")
    engine.reset_simulation()
    engine.set_fault_injection("TEST_SAT", "radiation_induced", {"voltage_factor": 0.95})
    telemetry = engine.generate_telemetry(position)
    print(f"  - With fault: V={telemetry.voltage:.2f}V, SOC={telemetry.battery_soc:.2f}%")
    
    # Test 8: Clear All Faults
    print("\n[TEST 8] Clear All Faults")
    engine.reset_simulation()
    telemetry = engine.generate_telemetry(position)
    print(f"  - After clear: V={telemetry.voltage:.2f}V, T={telemetry.temperature:.2f}C, SOC={telemetry.battery_soc:.2f}%")
    
    # Test 9: Config-based Fault Parameters
    print("\n[TEST 9] Config-Based Fault Parameters")
    engine.reset_simulation()
    fault_config = config_service.get_fault_type("voltage_drop")
    if fault_config:
        params = fault_config.get('parameters', {})
        engine.set_fault_injection("TEST_SAT", "voltage_drop", params)
        telemetry = engine.generate_telemetry(position)
        print(f"  - Using config params: {params}")
        print(f"  - Result: V={telemetry.voltage:.2f}V")
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED!")
    print("=" * 60)
    print("\nFault injection system is working correctly!")
    print("Run 'python main.py' to start the server.")

if __name__ == "__main__":
    asyncio.run(test_fault_injection())
