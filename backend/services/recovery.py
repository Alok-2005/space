"""
Recovery Agent - Autonomous FDIR (Failure Detection, Isolation, and Recovery)
Generates recovery scripts based on fault diagnosis and SOPs
"""
import uuid
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from models.state import (
    FaultDiagnosis, RecoveryScript, RecoveryStep, 
    AgentMessage, TelemetryPoint
)
from services.librarian import LibrarianAgent


@dataclass
class RecoveryTemplate:
    """Template for specific fault recovery"""
    fault_pattern: str
    subsystem: str
    priority: int
    estimated_duration: int  # seconds
    steps: List[Dict]
    prerequisites: List[str]
    verification_checks: List[str]


class RecoveryKnowledgeBase:
    """
    Built-in recovery procedures for common satellite faults
    In production, this would be loaded from mission databases
    """
    
    def __init__(self):
        self.templates: Dict[str, RecoveryTemplate] = {
            'BATTERY_UNDERVOLTAGE': RecoveryTemplate(
                fault_pattern='BATTERY_UNDERVOLTAGE',
                subsystem='Electrical Power System',
                priority=9,
                estimated_duration=300,
                steps=[
                    {
                        'action': 'Switch to high-gain solar array configuration',
                        'command': 'EPS_SET_ARRAY_MODE(HIGH_GAIN)',
                        'expected_outcome': 'Solar array efficiency increased to 95%',
                        'timeout': 60,
                        'rollback': 'EPS_SET_ARRAY_MODE(NOMINAL)'
                    },
                    {
                        'action': 'Disable non-critical subsystems',
                        'command': 'SUBSYS_DISABLE(COMMS_HIGH_RATE, PAYLOAD_IMAGING, HEATER_AUX)',
                        'expected_outcome': 'Power load reduced by 40%',
                        'timeout': 30,
                        'rollback': 'SUBSYS_ENABLE(COMMS_HIGH_RATE, PAYLOAD_IMAGING, HEATER_AUX)'
                    },
                    {
                        'action': 'Enter power-safe mode with reduced duty cycle',
                        'command': 'EPS_SET_MODE(POWER_SAFE, DUTY_CYCLE_20PCT)',
                        'expected_outcome': 'Battery discharge rate reduced to safe levels',
                        'timeout': 120,
                        'rollback': 'EPS_SET_MODE(NOMINAL)'
                    },
                    {
                        'action': 'Verify battery voltage recovery',
                        'command': 'VERIFY_VOLTAGE(>24.0V, DURATION_60S)',
                        'expected_outcome': 'Bus voltage stabilized above 24V',
                        'timeout': 60,
                        'rollback': None
                    }
                ],
                prerequisites=['Solar arrays functional', 'Battery not physically damaged'],
                verification_checks=[
                    'Battery voltage > 24V',
                    'Solar array current > 2A',
                    'Non-critical subsystems offline'
                ]
            ),
            
            'BATTERY_DEGRADATION': RecoveryTemplate(
                fault_pattern='BATTERY_DEGRADATION',
                subsystem='Electrical Power System',
                priority=7,
                estimated_duration=600,
                steps=[
                    {
                        'action': 'Reduce maximum charge current to prevent further degradation',
                        'command': 'EPS_SET_CHARGE_CURRENT(MAX_0_5C)',
                        'expected_outcome': 'Charge rate limited to 0.5C',
                        'timeout': 30,
                        'rollback': 'EPS_SET_CHARGE_CURRENT(MAX_1C)'
                    },
                    {
                        'action': 'Implement charge-discharge cycling profile',
                        'command': 'EPS_ENABLE_BATTERY_RECONDITIONING()',
                        'expected_outcome': 'Battery capacity optimization initiated',
                        'timeout': 300,
                        'rollback': 'EPS_DISABLE_BATTERY_RECONDITIONING()'
                    },
                    {
                        'action': 'Continuous battery health monitoring',
                        'command': 'EPS_SET_MONITORING_INTERVAL(30S)',
                        'expected_outcome': 'Enhanced monitoring active',
                        'timeout': 30,
                        'rollback': 'EPS_SET_MONITORING_INTERVAL(300S)'
                    }
                ],
                prerequisites=['Battery management system operational'],
                verification_checks=[
                    'Battery SOH degradation rate < 0.1% per day',
                    'Charge acceptance > 80%'
                ]
            ),
            
            'THERMAL_ANOMALY': RecoveryTemplate(
                fault_pattern='THERMAL_ANOMALY',
                subsystem='Thermal Control System',
                priority=8,
                estimated_duration=480,
                steps=[
                    {
                        'action': 'Adjust thermal control setpoints',
                        'command': 'TCS_SET_TEMP_SETPOINT(20.0, DEADBAND_5.0)',
                        'expected_outcome': 'Temperature regulation tightened',
                        'timeout': 60,
                        'rollback': 'TCS_SET_TEMP_SETPOINT(25.0, DEADBAND_10.0)'
                    },
                    {
                        'action': 'Activate backup heaters if temperature low',
                        'command': 'TCS_ENABLE_BACKUP_HEATERS()',
                        'expected_outcome': 'Redundant heating active',
                        'timeout': 120,
                        'rollback': 'TCS_DISABLE_BACKUP_HEATERS()'
                    },
                    {
                        'action': 'Modulate radiator louvers for increased dissipation',
                        'command': 'TCS_SET_LOUVER_POSITION(75PCT_OPEN)',
                        'expected_outcome': 'Heat rejection capacity increased',
                        'timeout': 180,
                        'rollback': 'TCS_SET_LOUVER_POSITION(NOMINAL)'
                    },
                    {
                        'action': 'Verify thermal stability',
                        'command': 'VERIFY_THERMAL_STABILITY(DURATION_300S, VARIANCE_2.0)',
                        'expected_outcome': 'Temperature within operational limits',
                        'timeout': 300,
                        'rollback': None
                    }
                ],
                prerequisites=['Thermal sensors operational', 'Heater circuits functional'],
                verification_checks=[
                    'Temperature within ±5°C of setpoint',
                    'No thermal gradients > 10°C across spacecraft'
                ]
            ),
            
            'THERMAL_RUNAWAY': RecoveryTemplate(
                fault_pattern='THERMAL_RUNAWAY',
                subsystem='Thermal Control System',
                priority=10,
                estimated_duration=180,
                steps=[
                    {
                        'action': 'EMERGENCY: Open all radiator louvers',
                        'command': 'TCS_SET_LOUVER_POSITION(100PCT_OPEN)',
                        'expected_outcome': 'Maximum heat rejection enabled',
                        'timeout': 30,
                        'rollback': None  # No rollback for emergency actions
                    },
                    {
                        'action': 'Disable all non-essential heat sources',
                        'command': 'SUBSYS_DISABLE_PAYLOADS()',
                        'expected_outcome': 'Internal heat generation minimized',
                        'timeout': 30,
                        'rollback': None
                    },
                    {
                        'action': 'Activate emergency thermal bypass',
                        'command': 'TCS_ENABLE_EMERGENCY_BYPASS()',
                        'expected_outcome': 'Coolant flow rerouted for maximum cooling',
                        'timeout': 60,
                        'rollback': None
                    }
                ],
                prerequisites=['Emergency thermal system intact'],
                verification_checks=[
                    'Temperature decreasing at > 0.5°C/min',
                    'Emergency bypass flow confirmed'
                ]
            ),
            
            'REACTION_WHEEL_FAULT': RecoveryTemplate(
                fault_pattern='REACTION_WHEEL_FAULT',
                subsystem='Attitude Control',
                priority=8,
                estimated_duration=420,
                steps=[
                    {
                        'action': 'Isolate faulty reaction wheel',
                        'command': 'ADCS_ISOLATE_RW(RW_X)',  # Faulty wheel identified in diagnosis
                        'expected_outcome': 'Faulty wheel electrically isolated',
                        'timeout': 30,
                        'rollback': 'ADCS_ENABLE_RW(RW_X)'
                    },
                    {
                        'action': 'Redistribute momentum to healthy wheels',
                        'command': 'ADCS_REDISTRIBUTE_MOMENTUM()',
                        'expected_outcome': 'Attitude control maintained with 2 wheels',
                        'timeout': 120,
                        'rollback': 'ADCS_RESET_MOMENTUM_DISTRIBUTION()'
                    },
                    {
                        'action': 'Activate magnetic torquers for momentum dumping',
                        'command': 'ADCS_ENABLE_MTQ(MOMENTUM_DUMPING)',
                        'expected_outcome': 'Excess momentum removed from system',
                        'timeout': 180,
                        'rollback': 'ADCS_DISABLE_MTQ()'
                    },
                    {
                        'action': 'Verify pointing accuracy',
                        'command': 'ADCS_VERIFY_POINTING(ACCURACY_0.1DEG)',
                        'expected_outcome': 'Spacecraft pointing within specifications',
                        'timeout': 90,
                        'rollback': None
                    }
                ],
                prerequisites=['Minimum 2 reaction wheels operational', 'Magnetic torquers functional'],
                verification_checks=[
                    'Pointing accuracy < 0.1 degrees',
                    'No wheel speed saturation'
                ]
            ),
            
            'POWER_BUS_FAULT': RecoveryTemplate(
                fault_pattern='POWER_BUS_FAULT',
                subsystem='Electrical Power System',
                priority=9,
                estimated_duration=360,
                steps=[
                    {
                        'action': 'Switch to redundant power bus',
                        'command': 'EPS_SWITCH_BUS(BUS_REDUNDANT)',
                        'expected_outcome': 'Power supplied from redundant bus',
                        'timeout': 30,
                        'rollback': 'EPS_SWITCH_BUS(BUS_PRIMARY)'
                    },
                    {
                        'action': 'Isolate faulted bus segment',
                        'command': 'EPS_ISOLATE_BUS_SEGMENT(FAULTED)',
                        'expected_outcome': 'Fault isolated from main power system',
                        'timeout': 30,
                        'rollback': None
                    },
                    {
                        'action': 'Verify load transfer',
                        'command': 'VERIFY_BUS_LOADS(NOMINAL)',
                        'expected_outcome': 'All subsystems receiving power',
                        'timeout': 60,
                        'rollback': None
                    },
                    {
                        'action': 'Continuous bus monitoring',
                        'command': 'EPS_SET_BUS_MONITORING(HIGH_FREQUENCY)',
                        'expected_outcome': 'Enhanced fault detection active',
                        'timeout': 240,
                        'rollback': 'EPS_SET_BUS_MONITORING(NORMAL)'
                    }
                ],
                prerequisites=['Redundant bus functional'],
                verification_checks=[
                    'Bus voltage stable within ±5%',
                    'No current spikes detected',
                    'All subsystems nominal'
                ]
            ),
            
            'VOLTAGE_DROP': RecoveryTemplate(
                fault_pattern='VOLTAGE_DROP',
                subsystem='Electrical Power System',
                priority=9,
                estimated_duration=360,
                steps=[
                    {
                        'action': 'Deploy auxiliary solar array panels',
                        'command': 'EPS_DEPLOY_AUX_SOLAR(STAGE_1)',
                        'expected_outcome': 'Increased power generation',
                        'timeout': 60,
                        'rollback': None
                    },
                    {
                        'action': 'Switch to redundant regulator module',
                        'command': 'EPS_SWITCH_REGULATOR(UNIT_B)',
                        'expected_outcome': 'Voltage stabilized at 28V',
                        'timeout': 45,
                        'rollback': 'EPS_SWITCH_REGULATOR(UNIT_A)'
                    },
                    {
                        'action': 'Isolate non-essential instrument loads',
                        'command': 'EPS_SHED_LOADS(PRIORITY_LOW)',
                        'expected_outcome': 'Bus voltage recovery to nominal',
                        'timeout': 30,
                        'rollback': 'EPS_RESTORE_LOADS()'
                    }
                ],
                prerequisites=['Auxiliary panels available', 'Regulator Unit B healthy'],
                verification_checks=[
                    'Bus voltage > 26V',
                    'Battery discharge rate stabilized'
                ]
            ),
            
            'BATTERY_UNDERVOLTAGE': RecoveryTemplate(
                fault_pattern='BATTERY_UNDERVOLTAGE',
                subsystem='Electrical Power System',
                priority=10,
                estimated_duration=480,
                steps=[
                    {
                        'action': 'Initiate emergency battery heater',
                        'command': 'EPS_HEATER_CONTROL(ON, BATTERY)',
                        'expected_outcome': 'Internal resistance reduced',
                        'timeout': 60,
                        'rollback': 'EPS_HEATER_CONTROL(OFF)'
                    },
                    {
                        'action': 'Disable non-critical payload loads',
                        'command': 'EPS_LOAD_SHEDDING(PAYLOAD_ALL)',
                        'expected_outcome': 'Immediate draw reduction',
                        'timeout': 30,
                        'rollback': 'EPS_RESTORE_PAYLOAD()'
                    },
                    {
                        'action': 'Orient panels for maximum solar incidence',
                        'command': 'ADCS_TRACK_SUN(MAX_FLUX)',
                        'expected_outcome': 'Charge current maximized',
                        'timeout': 120,
                        'rollback': None
                    }
                ],
                prerequisites=['Battery temperature within safe limits'],
                verification_checks=[
                    'SOC trend reversed',
                    'Bus voltage recovery'
                ]
            ),
            
            'UNKNOWN_ANOMALY': RecoveryTemplate(
                fault_pattern='UNKNOWN_ANOMALY',
                subsystem='General',
                priority=5,
                estimated_duration=600,
                steps=[
                    {
                        'action': 'Collect extended telemetry snapshot',
                        'command': 'TM_CAPTURE_EXTENDED_SNAPSHOT(DURATION_60S)',
                        'expected_outcome': 'Comprehensive system state captured',
                        'timeout': 60,
                        'rollback': None
                    },
                    {
                        'action': 'Enter safe mode for autonomous monitoring',
                        'command': 'SYS_ENTER_SAFE_MODE(AUTONOMOUS_MONITORING)',
                        'expected_outcome': 'Satellite in safe mode, awaiting ground commands',
                        'timeout': 120,
                        'rollback': 'SYS_EXIT_SAFE_MODE()'
                    },
                    {
                        'action': 'Transmit diagnostic data to ground',
                        'command': 'COMMS_TRANSMIT_DIAGNOSTICS(PRIORITY_HIGH)',
                        'expected_outcome': 'Diagnostic packet queued for transmission',
                        'timeout': 300,
                        'rollback': None
                    }
                ],
                prerequisites=['Communication system functional'],
                verification_checks=[
                    'Safe mode entry confirmed',
                    'Ground contact established'
                ]
            ),
            
            'COMMUNICATION_LOSS': RecoveryTemplate(
                fault_pattern='COMMUNICATION_LOSS',
                subsystem='Communication Subsystem',
                priority=9,
                estimated_duration=300,
                steps=[
                    {
                        'action': 'Switch to redundant transponder unit',
                        'command': 'COMMS_SWITCH_TRANSPONDER(UNIT_B)',
                        'expected_outcome': 'Link re-established on backup unit',
                        'timeout': 60,
                        'rollback': 'COMMS_SWITCH_TRANSPONDER(UNIT_A)'
                    },
                    {
                        'action': 'Reset antenna pointing to ground station zenith',
                        'command': 'ADCS_SET_ANTENNA_POINTING(ZENITH)',
                        'expected_outcome': 'Antenna gain maximized for ground contact',
                        'timeout': 90,
                        'rollback': None
                    },
                    {
                        'action': 'Increase transmit power to emergency levels',
                        'command': 'COMMS_SET_TX_POWER(MAX_20W)',
                        'expected_outcome': 'Signal strength increased by 6dB',
                        'timeout': 30,
                        'rollback': 'COMMS_SET_TX_POWER(NOMINAL_5W)'
                    }
                ],
                prerequisites=['Auxiliary power available', 'Ground station in view'],
                verification_checks=[
                    'Carrier lock detected',
                    'Bit error rate < 1e-5',
                    'Two-way ranging established'
                ]
            ),
            
            'SOLAR_PANEL_DEGRADATION': RecoveryTemplate(
                fault_pattern='SOLAR_PANEL_DEGRADATION',
                subsystem='Electrical Power System',
                priority=6,
                estimated_duration=300,
                steps=[
                    {
                        'action': 'Initiate solar array drive mechanism (SADM) recalibration',
                        'command': 'EPS_RECALIBRATE_SADM()',
                        'expected_outcome': 'Sun tracking accuracy improved to 0.5 deg',
                        'timeout': 120,
                        'rollback': None
                    },
                    {
                        'action': 'Execute high-power burn-off of surface contaminants',
                        'command': 'EPS_SUN_POINTING_OUTFIT(HIGH_INTENSITY)',
                        'expected_outcome': 'Solar flux absorption increased by 5%',
                        'timeout': 180,
                        'rollback': None
                    }
                ],
                prerequisites=['SADM healthy', 'Orientation control active'],
                verification_checks=[
                    'Power generation stable',
                    'SADM tracking within limits'
                ]
            ),
            
            'RADIATION_INDUCED': RecoveryTemplate(
                fault_pattern='RADIATION_INDUCED',
                subsystem='Multiple Systems',
                priority=10,
                estimated_duration=420,
                steps=[
                    {
                        'action': 'Reset on-board computer memory partitions',
                        'command': 'OBDH_RESET_PARTITIONS(ALL)',
                        'expected_outcome': 'Single-event upsets (SEU) cleared from RAM',
                        'timeout': 60,
                        'rollback': None
                    },
                    {
                        'action': 'Re-sync Attitude Control gyros',
                        'command': 'ADCS_GYRO_RESYNC()',
                        'expected_outcome': 'Sensor noise reduced to nominal levels',
                        'timeout': 120,
                        'rollback': None
                    },
                    {
                        'action': 'Switch to radiation-hardened backup processor',
                        'command': 'SYS_SWITCH_TO_RAD_HARD_PROCESSOR()',
                        'expected_outcome': 'System stability maintained during storm',
                        'timeout': 180,
                        'rollback': 'SYS_SWITCH_TO_PRIMARY_PROCESSOR()'
                    }
                ],
                prerequisites=['Backup processor available'],
                verification_checks=[
                    'Processor error rate < 1 per hour',
                    'Memory checksums valid'
                ]
            )
        }
        
    def get_template(self, fault_type: str) -> Optional[RecoveryTemplate]:
        """Get recovery template for fault type"""
        return self.templates.get(fault_type)
        
    def list_available_templates(self) -> List[str]:
        """List all available recovery templates"""
        return list(self.templates.keys())


class RecoveryAgent:
    """
    Autonomous recovery script generation agent
    Combines fault diagnosis with SOPs to create actionable recovery procedures
    """
    
    def __init__(self, librarian: Optional[LibrarianAgent] = None):
        self.knowledge_base = RecoveryKnowledgeBase()
        self.librarian = librarian or LibrarianAgent()
        
    def generate_recovery_script(self, 
                                diagnosis: Dict,
                                telemetry: List[TelemetryPoint],
                                context: Optional[str] = None) -> Tuple[RecoveryScript, AgentMessage]:
        """
        Generate a complete recovery script based on fault diagnosis
        """
        fault_type = diagnosis.get('fault_type', 'UNKNOWN_ANOMALY')
        fault_id = diagnosis.get('fault_id', f"FLT-{datetime.now().strftime('%Y%m%d%H%M%S')}")
        
        # Check for JIT context from NASA
        jit_context = ""
        if context and "JIT_SOP:" in context:
            jit_context = context.split("JIT_SOP:")[1].strip()
            
        # Log thinking process
        thinking_msg = AgentMessage(
            agent_name="Recovery Agent",
            message_type="thinking",
            content=f"🔍 Analyzing {fault_type} fault. ",
            metadata={'fault_type': fault_type}
        )
        
        # 1. Retrieve base template
        template = self.knowledge_base.get_template(fault_type)
        if not template:
            template = self.knowledge_base.get_template('UNKNOWN_ANOMALY')
            thinking_msg.content += " Using safe mode fallback template. "

        if jit_context:
            thinking_msg.content += f" Found local template, patching with JIT technical intel."
        else:
            # Check if we have abstracts we can use as fallback JIT context
            abstractions = [c.get('description', '') for c in (diagnosis.get('nasa_citations', []) or []) if c.get('description')]
            if abstractions:
                jit_context = "Fallback from Metadata: " + " ".join(abstractions[:2])
                thinking_msg.content += " Synthesizing from NASA metadata (Abstracts)."
            else:
                thinking_msg.content += f" Found template with {len(template.steps)} steps."
                
        # Retrieve SOP from librarian (local RAG)
        sop = self.librarian.retrieve_sop(
            fault_type=template.fault_pattern,
            subsystem=template.subsystem,
            context=context or jit_context
        )
        
        if sop.get('found'):
            thinking_msg.content += f" Enhanced with local SOP from {', '.join(sop['sources'])}."
            
        # Generate recovery steps
        steps = []
        for i, step_data in enumerate(template.steps):
            action = step_data['action']
            # Dynamic tagging based on source
            if jit_context:
                if "[NASA-METADATA]" not in action and "[NASA-JIT]" not in action:
                    tag = "[NASA-JIT]" if "Fallback" not in jit_context else "[NASA-META]"
                    action = f"{tag} {action}"
                
            step = RecoveryStep(
                step_number=i + 1,
                action=action,
                command=step_data['command'],
                expected_outcome=step_data['expected_outcome'],
                timeout_seconds=step_data['timeout'],
                rollback_command=step_data.get('rollback')
            )
            steps.append(step)
            
        # Create recovery script
        script = RecoveryScript(
            script_id=f"REC-{fault_id.split('-')[1]}-{uuid.uuid4().hex[:6].upper()}",
            fault_id=fault_id,
            priority=template.priority,
            estimated_duration=template.estimated_duration,
            population_at_risk=0,
            steps=steps,
            prerequisites=template.prerequisites.copy(),
            verification_checks=template.verification_checks.copy()
        )
        
        # Update thinking message with result
        thinking_msg.content += f" Generated recovery script {script.script_id}."
        
        return script, thinking_msg

        
    def customize_for_telemetry(self, script: RecoveryScript,
                               telemetry: List[TelemetryPoint]) -> RecoveryScript:
        """
        Customize recovery script based on current telemetry conditions
        """
        if not telemetry:
            return script
            
        latest = telemetry[-1]
        
        # Adjust for specific conditions
        customized_steps = []
        
        for step in script.steps:
            # Check if step is relevant to current conditions
            if 'BATTERY' in script.fault_id and latest.battery_soc < 20:
                # Prioritize battery steps
                if 'battery' in step.action.lower() or 'power' in step.action.lower():
                    step = RecoveryStep(
                        step_number=step.step_number,
                        action=f"[CRITICAL] {step.action}",
                        command=step.command,
                        expected_outcome=step.expected_outcome,
                        timeout_seconds=max(30, step.timeout_seconds // 2),
                        rollback_command=step.rollback_command
                    )
                    
            customized_steps.append(step)
            
        # Recalculate duration
        new_duration = sum(s.timeout_seconds for s in customized_steps)
        
        return RecoveryScript(
            script_id=script.script_id,
            fault_id=script.fault_id,
            priority=script.priority,
            estimated_duration=new_duration,
            population_at_risk=script.population_at_risk,
            steps=customized_steps,
            prerequisites=script.prerequisites,
            verification_checks=script.verification_checks
        )
        
    def estimate_success_probability(self, script: RecoveryScript,
                                    telemetry: List[TelemetryPoint]) -> float:
        """
        Estimate probability of successful recovery execution
        """
        if not telemetry:
            return 0.5  # Unknown
            
        latest = telemetry[-1]
        
        # Base probability
        base_prob = 0.8
        
        # Adjust based on conditions
        adjustments = []
        
        # Battery condition
        if latest.battery_soc < 30:
            adjustments.append(-0.2)
        elif latest.battery_soc < 50:
            adjustments.append(-0.1)
            
        # Temperature condition
        if abs(latest.temperature - 20) > 20:  # Far from nominal
            adjustments.append(-0.15)
            
        # Complexity factor
        complexity_penalty = len(script.steps) * 0.02
        adjustments.append(-complexity_penalty)
        
        # Calculate final probability
        final_prob = base_prob + sum(adjustments)
        
        return max(0.1, min(0.95, final_prob))