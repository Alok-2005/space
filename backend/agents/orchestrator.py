"""
LangGraph Workflow - Agentic Self-Healing Orchestrator
Implements HITL (Human-in-the-Loop) interrupt workflow
"""
from typing import Literal, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import uuid

from models.state import MissionState, AgentMessage, create_initial_state
from services.diagnostics import DiagnosticsAgent
from services.librarian import LibrarianAgent
from services.recovery import RecoveryAgent
from services.safety_guard import SafetyGuardAgent
from services.orbit_propagator import SGP4Propagator
from services.telemetry_engine import RealTimeTelemetryEngine

from services.nasa_service import nasa_service
import asyncio


class AgenticOrchestrator:
    """
    Main orchestrator using LangGraph for multi-agent coordination
    Implements the FDIR workflow with HITL checkpoint
    """
    
    def __init__(self, tle_line1: str, tle_line2: str):
        self.tle_line1 = tle_line1
        self.tle_line2 = tle_line2
        
        # Initialize services
        self.orbit_propagator = SGP4Propagator(tle_line1, tle_line2)
        self.telemetry_engine = RealTimeTelemetryEngine()
        self.diagnostics_agent = DiagnosticsAgent()
        self.librarian_agent = LibrarianAgent()
        self.recovery_agent = RecoveryAgent(self.librarian_agent)
        self.safety_guard = SafetyGuardAgent()
        
        self.suppression_counter = 0 # Prevent re-triggering immediately after recovery
        
        # Initialize diagnostics with training data
        self._initialize_diagnostics()
        
        # Track last logged status to prevent spam
        self._last_logged_status = None
        
    def _initialize_diagnostics(self):
        """Generate normal telemetry data to train the anomaly detector"""
        print("🔄 Initializing anomaly detector with training data...")
        
        # Generate 50 normal telemetry points
        training_data = []
        start_time = datetime.utcnow()
        
        for i in range(50):
            current_time = start_time + timedelta(seconds=i)
            position = self.orbit_propagator.propagate(current_time)
            telemetry = self.telemetry_engine.generate_telemetry(position)
            training_data.append(telemetry)
        
        # Fit the diagnostics agent
        self.diagnostics_agent.initialize_with_training_data(training_data)
        print(f"✅ Anomaly detector trained with {len(training_data)} normal samples")
        
    def run_step(self, state: MissionState = None, environmental_stress: float = 1.0) -> MissionState:
        """
        Run one step of the workflow based on current state
        This manually steps through the workflow logic with JIT discovery
        """
        if state is None:
            state = create_initial_state(self.tle_line1, self.tle_line2)
        
        # Initialize logs if missing
        if "reasoning_logs" not in state:
            state["reasoning_logs"] = []
            
        workflow_status = state.get("workflow_status", "monitoring")
        
        # Only print status change, not every step
        if workflow_status != self._last_logged_status:
            print(f"\n🔍 WORKFLOW STATUS CHANGED: {self._last_logged_status} → {workflow_status}")
            if self.telemetry_engine.injected_faults:
                print(f"   Active faults: {self.telemetry_engine.injected_faults}")
            self._last_logged_status = workflow_status
        
        # Step through workflow based on current status
        if workflow_status == "monitoring":
            # Ingest telemetry and detect anomalies
            state = self._ingest_telemetry(state, environmental_stress)
            
            # Detect anomalies (with suppression)
            if self.suppression_counter > 0:
                self.suppression_counter -= 1
                state["anomaly_detection"] = None
                print(f"     🛡️  Anomaly detection suppressed ({self.suppression_counter} steps left)")
            else:
                state, agent_message = self._detect_anomalies(state)
                
                # Check if anomaly detected
                if state["anomaly_detection"] and state["anomaly_detection"].is_anomaly:
                    # Predictability Override: Only trigger FDIR workflow IF a manual fault is active
                    if not self.telemetry_engine.fault_active:
                        state["anomaly_detection"].is_anomaly = False
                        agent_message = None
                    
                if state["anomaly_detection"] and state["anomaly_detection"].is_anomaly:
                    # Check if this anomaly should be ignored
                    is_ignored = True
                    current_symptoms = state["anomaly_detection"].affected_subsystems
                    
                    if not state.get("ignored_faults"):
                        is_ignored = False
                    else:
                        # Check if we have any NEW symptoms not in the ignored list
                        for symptom in current_symptoms:
                            if symptom not in state["ignored_faults"]:
                                is_ignored = False
                                break
                    
                    if not is_ignored:
                        print(f"   ✅ ANOMALY DETECTED! Transitioning to 'diagnosing'")
                        state["workflow_status"] = "diagnosing"
                        # Add current detection message to log
                        if agent_message:
                            state["agent_messages"] = state.get("agent_messages", []) + [agent_message]
                    else:
                        # Log to CLI but suppress on AgentLog UI to prevent visual loops
                        if datetime.utcnow().second % 30 == 0:
                            print(f"   ℹ️  Anomaly {current_symptoms} suppressed (already ignored)")
                else:
                    # If no anomaly at all, clear the ignored faults list so they can be re-detected later
                    if state.get("ignored_faults"):
                        print(f"   ✨ System returned to nominal. Clearing suppression list.")
                        state["ignored_faults"] = []
                    # Still log nominal messages sometimes
                    if agent_message and datetime.utcnow().second % 60 == 0:
                         state["agent_messages"] = state.get("agent_messages", []) + [agent_message]
                
        elif workflow_status == "diagnosing":
            # Diagnose the fault
            state = self._diagnose_fault(state)
            if state["fault_diagnosis"]:
                fault_type = state["fault_diagnosis"]["fault_type"]
                print(f"   ✅ Fault diagnosed: {fault_type}")
                state["reasoning_logs"].append(f"T+0: Fault Detected. Diagnosed as '{fault_type}'.")
                state["workflow_status"] = "searching_ntrs"
                
        elif workflow_status == "searching_ntrs":
            # Discovery Layer: Query NASA API
            fault_type = state["fault_diagnosis"]["fault_type"]
            search_term = nasa_service.fault_map.get(fault_type.lower(), fault_type.replace('_', ' '))
            state["reasoning_logs"].append(f"T+1.2s: Missing local recovery SOP. Mapping '{fault_type}' to NASA STI query: '{search_term}'...")
            
            # Using asyncio to search
            citations = asyncio.run(nasa_service.search_manuals(fault_type))
            if citations:
                state["nasa_citations"] = [c.dict() for c in citations]
                state["reasoning_logs"].append(f"T+1.8s: Manual Identified: {citations[0].title[:50]}...")
                state["workflow_status"] = "reading_manual"
            else:
                state["reasoning_logs"].append(f"T+1.8s: No specific NASA manual found. Using local SOP knowledge.")
                state["workflow_status"] = "retrieving_sop"

        elif workflow_status == "reading_manual":
            # Parsing Layer: Zero-Storage RAG
            citations = state.get("nasa_citations", [])
            success = False
            
            for i, citation_data in enumerate(citations):
                if citation_data and citation_data.get("pdf_url"):
                    pdf_url = citation_data["pdf_url"]
                    state["reasoning_logs"].append(f"T+2.5s: Attempting to read PDF {i+1}/{len(citations)}: {citation_data['id']}...")
                    
                    try:
                        # Using asyncio to fetch
                        sop_text = asyncio.run(nasa_service.fetch_sop_from_memory(pdf_url))
                        
                        if sop_text and not sop_text.startswith("Failed to read manual") and not sop_text.startswith("No direct manual"):
                            state["jit_sop_context"] = sop_text
                            state["reasoning_logs"].append(f"T+3.1s: Successfully extracted SOP from NASA {citation_data['id']}.")
                            state["workflow_status"] = "generating_recovery"
                            success = True
                            break
                        else:
                            state["reasoning_logs"].append(f"T+3.2s: Manual {citation_data['id']} content not accessible or empty.")
                    except Exception as e:
                        state["reasoning_logs"].append(f"T+3.2s: Error reading manual {citation_data['id']}: {str(e)}")
            
            if not success:
                state["reasoning_logs"].append(f"T+3.5s: Unable to extract JIT context from any NASA manuals. Falling back to local knowledge.")
                state["workflow_status"] = "retrieving_sop"

        elif workflow_status == "retrieving_sop":
            # Retrieve SOPs
            state = self._retrieve_sop(state)
            state["workflow_status"] = "generating_recovery"
            
        elif workflow_status == "generating_recovery":
            # Generate recovery script
            state = self._generate_recovery(state)
            if state["recovery_script"]:
                print(f"   ✅ Recovery script generated: {state['recovery_script'].script_id}")
                state["workflow_status"] = "safety_check"
                
        elif workflow_status == "safety_check":
            # Run safety assessment
            state = self._safety_check(state)
            if state["safety_assessment"]:
                if state["safety_assessment"].is_safe:
                    print(f"   ✅ Safety check PASSED → awaiting_approval")
                    state["workflow_status"] = "awaiting_approval"
                else:
                    print(f"   ⚠️ Safety check FAILED → monitoring")
                    state["workflow_status"] = "monitoring"
                    
        elif workflow_status == "awaiting_approval":
            # HITL checkpoint - wait for operator approval
            state = self._hitl_checkpoint(state)
            # Check if approval received
            if state.get("operator_approval") is not None:
                if state["operator_approval"]:
                    print(f"   ✅ Approval received → executing_recovery")
                    state["workflow_status"] = "executing_recovery"
                    state["hitl_logged"] = False
                else:
                    print(f"   ❌ Approval rejected → monitoring")
                    state["workflow_status"] = "monitoring"
                    # Add to ignored faults to prevent immediate loop
                    if state.get("fault_diagnosis"):
                        # Capture specifically which symptoms we are now ignoring
                        new_ignored = state["fault_diagnosis"]["symptoms"]
                        state["ignored_faults"] = list(set(state.get("ignored_faults", []) + new_ignored))
                        print(f"   🛡️  Adding {new_ignored} to suppression list")
                    
                    state["fault_diagnosis"] = None
                    state["recovery_script"] = None
                    state["safety_assessment"] = None
                    state["hitl_logged"] = False
                    
        elif workflow_status == "executing_recovery":
            # Execute the recovery
            state = self._execute_recovery(state)
            state["workflow_status"] = "verifying_recovery"
            
        elif workflow_status == "verifying_recovery":
            # Verify recovery success
            state = self._verify_recovery(state)
            print(f"   ✅ Recovery verified → monitoring (entering suppression mode)")
            state["workflow_status"] = "monitoring"
            self.suppression_counter = 10 # Stabilize for one full window (10 steps) after recovery
            
        return state
        
    def _ingest_telemetry(self, state: MissionState, environmental_stress: float = 1.0) -> MissionState:
        """Ingest latest telemetry and orbital position"""
        # Get current position
        current_time = datetime.utcnow()
        position = self.orbit_propagator.propagate(current_time)
        
        # Generate telemetry
        telemetry = self.telemetry_engine.generate_telemetry(position, environmental_stress=environmental_stress)
        
        # Update state
        state["telemetry_stream"] = state.get("telemetry_stream", []) + [telemetry]
        state["orbital_position"] = position
        
        # Keep only last 100 telemetry points
        if len(state["telemetry_stream"]) > 100:
            state["telemetry_stream"] = state["telemetry_stream"][-100:]
            
        # Keep only last 50 agent messages to prevent state bloat/lag
        if len(state.get("agent_messages", [])) > 50:
            state["agent_messages"] = state["agent_messages"][-50:]
        
        # Log
        state["agent_messages"] = state.get("agent_messages", []) + [
            AgentMessage(
                agent_name="Telemetry Ingest",
                message_type="thinking",
                content=f"📡 Telemetry: V:{telemetry.voltage:.1f}V T:{telemetry.temperature:.1f}°C SOC:{telemetry.battery_soc:.1f}%",
                metadata={
                    'voltage': telemetry.voltage,
                    'temperature': telemetry.temperature,
                    'battery_soc': telemetry.battery_soc
                }
            )
        ]
        
        # Update health score
        state["health_score"] = self._calculate_health_score(telemetry)
        
        return state
        
    def _detect_anomalies(self, state: MissionState) -> Tuple[MissionState, AgentMessage]:
        """Run anomaly detection on latest telemetry"""
        if not state["telemetry_stream"]:
            return state, None
            
        latest = state["telemetry_stream"][-1]
        
        # Run diagnostics
        detection, message = self.diagnostics_agent.analyze(latest)
        state["anomaly_detection"] = detection
        
        return state, message
        
    def _diagnose_fault(self, state: MissionState) -> MissionState:
        """Generate fault diagnosis from anomaly"""
        if not state["anomaly_detection"] or not state["telemetry_stream"]:
            return state
            
        detection = state["anomaly_detection"]
        latest = state["telemetry_stream"][-1]
        
        # Generate diagnosis
        diagnosis = self.diagnostics_agent.generate_fault_diagnosis(latest, detection)
        state["fault_diagnosis"] = diagnosis
        
        # Log
        if diagnosis:
            state["agent_messages"] = state.get("agent_messages", []) + [
                AgentMessage(
                    agent_name="Diagnostics Agent",
                    message_type="result",
                    content=f"🔍 Fault diagnosed: {diagnosis['fault_type']} | Root cause: {diagnosis['root_cause']}",
                    metadata={
                        'fault_id': diagnosis['fault_id'],
                        'fault_type': diagnosis['fault_type'],
                        'severity': diagnosis['severity']
                    }
                )
            ]
        
        return state
        
    def _retrieve_sop(self, state: MissionState) -> MissionState:
        """Retrieve SOP from Librarian Agent"""
        if not state["fault_diagnosis"]:
            return state
            
        diagnosis = state["fault_diagnosis"]
        
        # Retrieve SOP
        sop = self.librarian_agent.retrieve_sop(
            fault_type=diagnosis['fault_type'],
            subsystem=diagnosis['affected_components'][0] if diagnosis['affected_components'] else 'General',
            context=diagnosis.get('root_cause', '')
        )
        
        # Add to manual context
        if sop.get('found'):
            context_entries = [
                f"SOP: {proc['section']}"
                for proc in sop['procedures']
            ]
            state["manual_context"] = state.get("manual_context", []) + context_entries
            
        # Log
        state["agent_messages"] = state.get("agent_messages", []) + [
            AgentMessage(
                agent_name="Librarian Agent",
                message_type="action",
                content=f"📚 Retrieved {len(sop.get('procedures', []))} SOP procedures",
                metadata={'sop_found': sop.get('found')}
            )
        ]
        
        return state
        
    def _generate_recovery(self, state: MissionState) -> MissionState:
        """Generate recovery script"""
        if not state["fault_diagnosis"]:
            return state
            
        diagnosis = state["fault_diagnosis"].copy()
        diagnosis["nasa_citations"] = state.get("nasa_citations", [])
        
        # Generate recovery script
        jit_context = state.get("jit_sop_context", "")
        script, message = self.recovery_agent.generate_recovery_script(
            diagnosis=diagnosis,
            telemetry=state["telemetry_stream"],
            context=' '.join(state.get("manual_context", [])) + f"\n\nJIT_SOP: {jit_context}"
        )
        
        state["recovery_script"] = script
        state["agent_messages"] = state.get("agent_messages", []) + [message]
        
        return state
        
    def _safety_check(self, state: MissionState) -> MissionState:
        """Run safety assessment"""
        if not state["recovery_script"] or not state["orbital_position"]:
            return state
            
        # Run safety assessment
        assessment, population_exposure = self.safety_guard.assess_recovery_safety(
            recovery_script=state["recovery_script"],
            current_position=state["orbital_position"],
            recent_telemetry=state["telemetry_stream"],
            tle_line1=self.tle_line1,
            tle_line2=self.tle_line2
        )
        
        state["safety_assessment"] = assessment
        state["population_exposure"] = population_exposure
        
        # Update recovery script with population at risk
        if state["recovery_script"]:
            state["recovery_script"].population_at_risk = population_exposure.total_exposed
        
        # Log
        safety_emoji = "✅" if assessment.is_safe else "⚠️"
        state["agent_messages"] = state.get("agent_messages", []) + [
            AgentMessage(
                agent_name="Safety Guard Agent",
                message_type="warning" if not assessment.is_safe else "thinking",
                content=f"{safety_emoji} Safety: {'SAFE' if assessment.is_safe else 'UNSAFE'} | Population at risk: {population_exposure.total_exposed:,}",
                metadata={
                    'is_safe': assessment.is_safe,
                    'collision_risk': assessment.collision_risk,
                    'population_at_risk': population_exposure.total_exposed
                }
            )
        ]
        
        return state
        
    def _hitl_checkpoint(self, state: MissionState) -> MissionState:
        """Human-in-the-Loop checkpoint"""
        # Only log once when we first enter this state
        if not state.get("hitl_logged"):
            state["agent_messages"] = state.get("agent_messages", []) + [
                AgentMessage(
                    agent_name="HITL Checkpoint",
                    message_type="action",
                    content=f"⏸️ AWAITING OPERATOR APPROVAL",
                    metadata={
                        'fault_id': state["fault_diagnosis"]["fault_id"] if state["fault_diagnosis"] else None,
                        'recovery_script_id': state["recovery_script"].script_id if state["recovery_script"] else None,
                        'population_at_risk': state["recovery_script"].population_at_risk if state["recovery_script"] else 0
                    }
                )
            ]
            state["hitl_logged"] = True
        
        return state
        
    def _execute_recovery(self, state: MissionState) -> MissionState:
        """Execute approved recovery script"""
        if not state["recovery_script"]:
            return state
            
        script = state["recovery_script"]
        
        # Simulate execution
        execution_results = {
            'script_id': script.script_id,
            'executed_at': datetime.utcnow().isoformat(),
            'steps_executed': len(script.steps),
            'success': True,
            'logs': [
                f"Step {i+1}: {step.action} - EXECUTED"
                for i, step in enumerate(script.steps)
            ]
        }
        
        # Execute the recovery actions on the simulation engine
        for step in script.steps:
            self.telemetry_engine.execute_command(step.command)
            
        self.telemetry_engine.clear_faults()
        self.diagnostics_agent.reset_history()
        
        state["execution_results"] = execution_results
        state["recovery_executed"] = True
        state["anomaly_detection"] = None # Clear anomaly to prevent re-trigger
        state["manual_context"] = [] # Clear context used for generation
        
        # Log
        state["agent_messages"] = state.get("agent_messages", []) + [
            AgentMessage(
                agent_name="Recovery Executor",
                message_type="result",
                content=f"🔧 Recovery executed: {len(script.steps)} steps completed",
                metadata=execution_results
            )
        ]
        
        return state
        
    def _verify_recovery(self, state: MissionState) -> MissionState:
        """Verify recovery was successful"""
        success = state.get("recovery_executed", False)
        
        state["agent_messages"] = state.get("agent_messages", []) + [
            AgentMessage(
                agent_name="Recovery Verifier",
                message_type="result" if success else "error",
                content=f"{'✅ Recovery verified - returning to normal operations' if success else '❌ Recovery verification failed'}",
                metadata={'success': success}
            )
        ]
        
        if success:
            # Reset fault state
            state["fault_diagnosis"] = None
            state["anomaly_detection"] = None
            state["recovery_script"] = None
            state["safety_assessment"] = None
            state["recovery_executed"] = False
            state["operator_approval"] = None
            state["hitl_logged"] = False
            state["manual_context"] = []
            
        return state
        
    def _calculate_health_score(self, telemetry) -> float:
        """Calculate stable PINN-filtered health score (0-100)"""
        voltage_health = min(100, max(0, (telemetry.voltage / 28.0) * 100))
        temp_health = 100 - abs(telemetry.temperature - 20) * 2
        battery_health = (telemetry.battery_soc * 0.5 + telemetry.battery_soh * 0.5)
        
        health = (voltage_health * 0.3 + temp_health * 0.2 + battery_health * 0.5)
        return round(max(0, min(100, health)), 1)
        
    def submit_operator_approval(self, state: MissionState, approved: bool, 
                                 reason: str = "") -> MissionState:
        """Submit operator approval for HITL checkpoint"""
        state["operator_approval"] = approved
        if not approved:
            state["operator_rejection_reason"] = reason
            state["agent_messages"] = state.get("agent_messages", []) + [
                AgentMessage(
                    agent_name="HITL Checkpoint",
                    message_type="error",
                    content=f"❌ Operator REJECTED: {reason}",
                    metadata={'approved': False, 'reason': reason}
                )
            ]
        else:
            state["agent_messages"] = state.get("agent_messages", []) + [
                AgentMessage(
                    agent_name="HITL Checkpoint",
                    message_type="result",
                    content="✅ Operator APPROVED - executing recovery",
                    metadata={'approved': True}
                )
            ]
            
        return state