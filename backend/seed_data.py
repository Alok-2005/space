"""
Seed Data Script for ASTRARAKSHAK
Populates ChromaDB with realistic Satellite EPS Recovery Manuals
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.librarian import LibrarianAgent


def create_eps_recovery_manual():
    """
    Create comprehensive EPS (Electrical Power System) Recovery Manual
    Based on real NASA/ESA satellite procedures
    """
    return {
        'title': 'Satellite Electrical Power System (EPS) Recovery Manual',
        'source': 'NASA-STD-4003 / ECSS-E-ST-20C',
        'document_type': 'Standard Operating Procedure',
        'revision': 'Rev 2.1 - 2024',
        'sections': [
            {
                'title': '1. Battery Undervoltage Recovery',
                'content': '''
                Battery undervoltage conditions occur when the bus voltage drops below operational 
                thresholds, typically 24V for a 28V nominal system. This is a CRITICAL fault requiring 
                immediate autonomous response or ground intervention.
                
                ROOT CAUSES:
                - Excessive power demand from payload operations
                - Solar array degradation or pointing error
                - Battery cell degradation or imbalance
                - Eclipse season with insufficient battery capacity
                - Power distribution bus fault
                
                AUTONOMOUS RESPONSE PROTOCOL:
                1. Immediately disable non-essential loads (high-rate comms, imaging payloads, auxiliary heaters)
                2. Switch to maximum power point tracking (MPPT) on solar arrays
                3. Reduce duty cycle of essential subsystems to 20%
                4. Enable emergency charge mode if in sunlight
                5. Transmit high-priority alarm to ground
                
                RECOVERY VERIFICATION:
                - Bus voltage > 24V sustained for 60 seconds
                - Battery current positive (charging) or neutral
                - Critical subsystems (ADCS, OBC, essential comms) operational
                ''',
                'subsections': [
                    {
                        'title': '1.1 Emergency Load Shedding',
                        'content': '''
                        When battery voltage drops below 24V, execute immediate load shedding:
                        
                        PRIORITY 1 - KEEP ONLINE:
                        - On-Board Computer (OBC)
                        - Attitude Determination and Control System (ADCS) - basic mode
                        - Essential telemetry and command (T&C) communications
                        - Critical thermal control (survival heaters)
                        
                        PRIORITY 2 - SHED IMMEDIATELY:
                        - High-rate science data transmission
                        - Imaging payload operations
                        - Experimental payloads
                        - Auxiliary heaters
                        - Non-essential lighting and indicators
                        
                        COMMAND SEQUENCE:
                        EPS_LOAD_SHED(PRIORITY_2)
                        EPS_SET_MODE(EMERGENCY)
                        EPS_DISABLE_PAYLOAD_BUS()
                        '''
                    },
                    {
                        'title': '1.2 Solar Array Recovery',
                        'content': '''
                        Maximize solar array output during undervoltage conditions:
                        
                        STEPS:
                        1. Verify solar array pointing (check sun sensor data)
                        2. If off-pointing > 5 degrees, command attitude correction
                        3. Switch to Maximum Power Point Tracking (MPPT) mode
                        4. Enable all solar array strings (if partially disabled)
                        5. Monitor array current and voltage for signs of degradation
                        
                        SUCCESS CRITERIA:
                        - Array current > 80% of predicted value for current sun angle
                        - MPPT efficiency > 95%
                        - No string current imbalance > 10%
                        '''
                    }
                ]
            },
            {
                'title': '2. Battery Degradation Management',
                'content': '''
                Battery State of Health (SOH) degradation is inevitable but can be managed 
                through proper operational procedures. Li-ion batteries typically degrade 
                2-3% per year under normal operations.
                
                DEGRADATION INDICATORS:
                - Reduced capacity during standard charge/discharge cycles
                - Increased internal resistance (voltage sag under load)
                - Uneven cell voltages during charge
                - Temperature rise during charging
                
                MITIGATION PROCEDURES:
                1. Reduce maximum Depth of Discharge (DoD) from 80% to 60%
                2. Limit charge current to 0.5C maximum
                3. Implement cell balancing during every charge cycle
                4. Reduce operating temperature range where possible
                5. Enable predictive capacity estimation algorithms
                
                RUL ESTIMATION:
                Remaining Useful Life (RUL) is calculated based on:
                - Cycle count and depth
                - Average operating temperature
                - Calendar aging (Arrhenius model)
                - Capacity fade rate
                
                Replace battery when SOH < 80% or RUL < 6 months
                ''',
                'subsections': [
                    {
                        'title': '2.1 Cell Balancing Procedure',
                        'content': '''
                        Cell balancing is critical for maximizing battery life and preventing 
                        overcharge/overdischarge of individual cells.
                        
                        PASSIVE BALANCING:
                        - Dissipate excess energy from high cells through resistors
                        - Trigger when cell voltage delta > 50mV
                        - Duration: Until delta < 20mV
                        - Power loss: 2-5% of charge energy
                        
                        ACTIVE BALANCING (if equipped):
                        - Transfer energy from high cells to low cells
                        - Higher efficiency (90%+) but more complex
                        - Trigger at same threshold
                        
                        BALANCING SCHEDULE:
                        - Full balancing: Every charge cycle
                        - Quick check: Every 24 hours
                        - Emergency balancing: When delta > 100mV
                        '''
                    },
                    {
                        'title': '2.2 Reconditioning Cycle',
                        'content': '''
                        Battery reconditioning can temporarily restore capacity in degraded cells:
                        
                        PROCEDURE:
                        1. Discharge battery to 20% SOC (controlled rate, 0.2C)
                        2. Hold at low SOC for 30 minutes (rest period)
                        3. Charge to 100% SOC at reduced rate (0.3C)
                        4. Hold at 100% for 1 hour (trickle charge)
                        5. Return to normal operations
                        
                        FREQUENCY:
                        - Normal operations: Every 6 months
                        - Degraded battery: Monthly
                        - Post-fault recovery: Once after fault cleared
                        
                        EXPECTED RESULTS:
                        - 5-15% temporary capacity restoration
                        - Improved cell voltage balance
                        - More accurate SOC estimation
                        '''
                    }
                ]
            },
            {
                'title': '3. Power Bus Fault Isolation',
                'content': '''
                Power bus faults can cause system-wide power loss if not quickly isolated. 
                Modern satellites use redundant buses with fault isolation at distribution points.
                
                FAULT TYPES:
                - Short circuit on distribution bus
                - Overcurrent from failed load
                - Arcing in power distribution units
                - Switching transient causing bus collapse
                
                ISOLATION PROCEDURE:
                1. Detect overcurrent (> 150% nominal for > 100ms)
                2. Trip current limiter on affected branch
                3. Attempt one automatic reset after 5 seconds
                4. If fault persists, permanently isolate branch
                5. Switch critical loads to redundant bus
                6. Report isolated branch to ground
                
                REDUNDANCY MANAGEMENT:
                - Primary Bus A: ADCS, Communications, OBC
                - Redundant Bus B: Payloads, Heaters, Experiments
                - Cross-strapping available for critical loads
                - Automatic failover time < 100ms
                ''',
                'subsections': [
                    {
                        'title': '3.1 Overcurrent Protection',
                        'content': '''
                        Overcurrent protection prevents damage to wiring and components:
                        
                        PROTECTION LEVELS:
                        Level 1: 110% nominal - Warning only
                        Level 2: 125% nominal - Current limiting activated
                        Level 3: 150% nominal - Trip after 100ms
                        Level 4: 200% nominal - Instantaneous trip
                        
                        TRIP CHARACTERISTICS:
                        - Inverse time curve: Higher current = faster trip
                        - Coordination: Branch trips before main bus
                        - Reset: Manual from ground or automatic after cooldown
                        
                        POST-TRIP ACTIONS:
                        1. Log trip event with current magnitude and duration
                        2. Attempt reset if commanded by ground
                        3. Monitor for repeated trips (intermittent fault)
                        4. Isolate permanently after 3 trips in 1 hour
                        '''
                    }
                ]
            },
            {
                'title': '4. Solar Array Anomaly Response',
                'content': '''
                Solar array anomalies can significantly reduce power generation capability. 
                Quick identification and mitigation are essential for mission continuity.
                
                ANOMALY TYPES:
                - String failure (open circuit)
                - Partial shading from appendages or debris
                - Arcing on array surface
                - Drive mechanism failure (tracking arrays)
                - Degradation from radiation or contamination
                
                DETECTION:
                - String current monitoring (imbalance > 10% indicates fault)
                - Voltage monitoring during eclipse exit
                - Power output vs. sun angle comparison
                - Visual inspection during ground passes (imaging satellites)
                
                RESPONSE PROCEDURES:
                1. Identify failed string(s) through current telemetry
                2. Disable failed strings to prevent arcing
                3. Redistribute power from remaining strings
                4. Update power budget predictions
                5. Consider mission mode adjustments
                
                RECONFIGURATION:
                - If 1 of 8 strings failed: Nominal operations continue
                - If 2-3 strings failed: Reduce payload operations
                - If >3 strings failed: Safe mode, emergency recovery
                ''',
                'subsections': [
                    {
                        'title': '4.1 String Isolation',
                        'content': '''
                        Isolate failed solar array strings to protect healthy sections:
                        
                        ISOLATION CRITERIA:
                        - String current < 50% of predicted for 5 minutes
                        - String voltage abnormal (high or low)
                        - String temperature > 20°C above nominal
                        - Arc detected by arc detection circuit
                        
                        ISOLATION COMMANDS:
                        SA_DISABLE_STRING(string_id)
                        SA_UPDATE_CONFIG()
                        SA_VERIFY_ISOLATION()
                        
                        POST-ISOLATION:
                        - Monitor adjacent strings for cascading failures
                        - Update maximum power predictions
                        - Adjust battery charge profiles
                        - Report to ground for mission planning
                        '''
                    }
                ]
            },
            {
                'title': '5. Thermal Control for EPS',
                'content': '''
                Temperature extremes severely impact battery performance and electronics reliability. 
                EPS components must be maintained within specified temperature ranges.
                
                OPERATING TEMPERATURE LIMITS:
                - Batteries: 0°C to 30°C (optimal: 10-20°C)
                - Power electronics: -20°C to 60°C
                - Solar arrays: -150°C to 110°C
                - Wiring: -65°C to 150°C
                
                HEATING REQUIREMENTS:
                - Batteries require heaters below 0°C
                - Power distribution units need survival heaters
                - Charge controllers generate heat during operation
                
                COOLING REQUIREMENTS:
                - Power electronics need radiators above 40°C
                - Battery charging produces heat (limit charge rate if hot)
                - Solar arrays may need backside cooling
                
                AUTONOMOUS THERMAL PROTECTION:
                1. If battery temp < -5°C: Disable charging, enable heaters
                2. If battery temp > 35°C: Limit charge current, increase cooling
                3. If power electronics > 55°C: Reduce switching frequency
                4. Emergency shutdown if any component exceeds limits
                ''',
                'subsections': [
                    {
                        'title': '5.1 Battery Thermal Management',
                        'content': '''
                        Batteries are the most thermally sensitive EPS component:
                        
                        COLD CONDITIONS (< 0°C):
                        - Li-ion batteries cannot charge below 0°C (lithium plating risk)
                        - Discharge capability reduced at low temperatures
                        - Heaters must bring batteries to 5°C before charging
                        - Use battery blankets and survival heaters
                        
                        HOT CONDITIONS (> 30°C):
                        - Accelerated degradation (Arrhenius relationship)
                        - Reduced charge acceptance
                        - Thermal runaway risk at > 60°C
                        - Reduce charge rate to 0.2C above 30°C
                        
                        HEATER CONTROL:
                        - Proportional control between 0°C and 10°C
                        - Deadband: ±2°C around setpoint
                        - Redundant heater circuits
                        - Current monitoring for heater health
                        '''
                    }
                ]
            }
        ]
    }


def create_thermal_control_manual():
    """Create Thermal Control System manual"""
    return {
        'title': 'Satellite Thermal Control System (TCS) Operations Manual',
        'source': 'NASA-STD-4003 / ECSS-E-ST-31C',
        'sections': [
            {
                'title': 'Thermal Runaway Emergency Procedures',
                'content': '''
                Thermal runaway is a catastrophic condition where component temperatures 
                increase uncontrollably, leading to permanent damage or mission loss.
                
                CAUSES:
                - Heater control failure (stuck ON)
                - Insufficient heat rejection (louver/door failure)
                - Internal heat generation exceeding design
                - Loss of cooling fluid circulation (pump failure)
                
                AUTONOMOUS RESPONSE:
                1. Disable all non-essential heat sources immediately
                2. Open all radiator louvers to 100%
                3. Enable emergency cooling bypass if available
                4. Shut down high-power payloads
                5. Enter safe mode with minimal operations
                6. Transmit emergency beacon to ground
                
                SUCCESS CRITERIA:
                - Temperature decreasing at > 0.5°C per minute
                - Peak temperature below component survival limits
                - Emergency cooling systems engaged
                ''',
                'subsections': []
            }
        ]
    }


def create_attitude_control_manual():
    """Create Attitude Control System manual"""
    return {
        'title': 'Attitude Determination and Control System (ADCS) Recovery Manual',
        'source': 'NASA-STD-4004 / ECSS-E-ST-60-10C',
        'sections': [
            {
                'title': 'Reaction Wheel Fault Recovery',
                'content': '''
                Reaction wheels are primary actuators for precision attitude control. 
                Loss of a wheel reduces control authority but mission can often continue.
                
                FAULT INDICATORS:
                - Excessive bearing vibration or noise
                - Motor current anomalies
                - Speed saturation (unable to desaturate)
                - Telemetry dropout
                - Temperature excursions
                
                ISOLATION PROCEDURE:
                1. Identify faulty wheel through diagnostic telemetry
                2. Command wheel to zero speed safely (ramp down)
                3. Electrically isolate wheel (disconnect motor drive)
                4. Redistribute momentum to remaining wheels
                5. Reconfigure control law for reduced actuator set
                
                THREE-WHEEL CONTROL:
                - Standard 4-wheel configuration has redundancy
                - 3-wheel operation still provides full 3-axis control
                - May need more frequent momentum dumping
                - Pointing accuracy may degrade slightly
                
                TWO-WHEEL EMERGENCY:
                - Can maintain attitude in spin-stabilized mode
                - Use magnetic torquers for momentum management
                - Limited pointing capability
                - Requires ground intervention for normal ops
                ''',
                'subsections': [
                    {
                        'title': 'Momentum Dumping with Magnetic Torquers',
                        'content': '''
                        Magnetic torquers (MTQs) provide momentum dumping capability:
                        
                        OPERATING PRINCIPLE:
                        - Electric current in coil interacts with Earth magnetic field
                        - Produces torque perpendicular to both field and coil axis
                        - Used to counteract accumulated momentum in reaction wheels
                        
                        DUMPING PROCEDURE:
                        1. Calculate required dipole moment based on wheel momentum
                        2. Command MTQ currents to generate opposing torque
                        3. Monitor wheel speeds during dumping
                        4. Stop when all wheels below saturation threshold
                        5. Return to normal control mode
                        
                        CONSTRAINTS:
                        - Only effective when magnetic field is strong (LEO)
                        - Torque direction limited by field geometry
                        - Cannot dump momentum parallel to local B-field
                        - Requires knowledge of local magnetic field vector
                        '''
                    }
                ]
            }
        ]
    }


def main():
    """Main seeding function"""
    print("🌱 Seeding ASTRARAKSHAK Vector Database...")
    print("=" * 60)
    
    # Initialize librarian
    librarian = LibrarianAgent()
    
    # Index documents
    documents = [
        create_eps_recovery_manual(),
        create_thermal_control_manual(),
        create_attitude_control_manual()
    ]
    
    total_chunks = 0
    for doc in documents:
        print(f"\n📚 Indexing: {doc['title']}")
        chunk_ids = librarian.index_document(doc)
        total_chunks += len(chunk_ids)
        print(f"   ✓ Indexed {len(chunk_ids)} chunks")
    
    print("\n" + "=" * 60)
    print(f"✅ Seeding complete! Total chunks indexed: {total_chunks}")
    
    # Test retrieval
    print("\n🧪 Testing retrieval...")
    test_results = librarian.semantic_search("battery undervoltage recovery", n_results=2)
    print(f"   ✓ Retrieved {len(test_results)} results for 'battery undervoltage recovery'")
    
    if test_results:
        print(f"   Top result: {test_results[0]['metadata']['section']}")
        print(f"   Confidence: {test_results[0]['similarity_score']:.2%}")
    
    # Show stats
    stats = librarian.get_stats()
    print(f"\n📊 Database Statistics:")
    print(f"   Total chunks: {stats['total_chunks']}")
    print(f"   Documents: {', '.join(stats['indexed_documents'])}")


if __name__ == "__main__":
    main()