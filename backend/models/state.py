"""
Core State Management for ASTRARAKSHAK Mission Control
Defines the MissionState TypedDict for LangGraph workflow
"""
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from pydantic import BaseModel, Field
import operator


# =============================================================================
# TELEMETRY MODELS
# =============================================================================

class TelemetryPoint(BaseModel):
    """Single telemetry measurement with timestamp"""
    timestamp: datetime = Field(..., description="ISO 8601 timestamp")
    voltage: float = Field(..., ge=0, le=50, description="Bus voltage in Volts")
    current: float = Field(..., ge=0, le=20, description="Current draw in Amperes")
    temperature: float = Field(..., ge=-100, le=100, description="Component temp in Celsius")
    torque_x: float = Field(..., description="Reaction wheel torque X-axis (Nm)")
    torque_y: float = Field(..., description="Reaction wheel torque Y-axis (Nm)")
    torque_z: float = Field(..., description="Reaction wheel torque Z-axis (Nm)")
    solar_flux: float = Field(..., ge=0, description="Solar flux measurement (W/m²)")
    battery_soc: float = Field(..., ge=0, le=100, description="Battery State of Charge %")
    battery_soh: float = Field(..., ge=0, le=100, description="Battery State of Health %")
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-16T10:30:00Z",
                "voltage": 28.5,
                "current": 2.3,
                "temperature": 15.2,
                "torque_x": 0.001,
                "torque_y": -0.002,
                "torque_z": 0.0005,
                "solar_flux": 1361.0,
                "battery_soc": 87.5,
                "battery_soh": 94.2
            }
        }


class AnomalyDetection(BaseModel):
    """Results from multivariate anomaly detection"""
    is_anomaly: bool = Field(..., description="Whether anomaly detected")
    reconstruction_error: float = Field(..., ge=0, description="PINN reconstruction error")
    anomaly_score: float = Field(..., ge=0, le=1, description="Normalized anomaly probability")
    affected_subsystems: List[str] = Field(default_factory=list)
    severity: str = Field(..., pattern="^(low|medium|high|critical)$")
    confidence: float = Field(..., ge=0, le=1, description="Model confidence")
    shapley_attributions: Dict[str, float] = Field(
        default_factory=dict,
        description="Gradient-based feature importance (Shapley Values)"
    )


# =============================================================================
# FAULT & RECOVERY MODELS
# =============================================================================

class FaultDiagnosis(BaseModel):
    """Comprehensive fault diagnosis output"""
    fault_id: str = Field(..., description="Unique fault identifier")
    fault_type: str = Field(..., description="Classified fault category")
    root_cause: str = Field(..., description="Identified root cause")
    symptoms: List[str] = Field(default_factory=list)
    affected_components: List[str] = Field(default_factory=list)
    time_detected: datetime = Field(default_factory=datetime.utcnow)
    rul_hours: Optional[float] = Field(
        None, 
        ge=0,
        description="Remaining Useful Life (RUL) Prognostics in hours"
    )


class RecoveryStep(BaseModel):
    """Individual recovery action"""
    step_number: int
    action: str
    command: str
    expected_outcome: str
    timeout_seconds: int
    rollback_command: Optional[str] = None


class RecoveryScript(BaseModel):
    """Complete recovery procedure"""
    script_id: str
    fault_id: str
    priority: int = Field(..., ge=1, le=10)
    estimated_duration: int = Field(..., description="Duration in seconds")
    population_at_risk: int = Field(..., ge=0, description="Exposed population count")
    steps: List[RecoveryStep]
    prerequisites: List[str] = Field(default_factory=list)
    verification_checks: List[str] = Field(default_factory=list)


# =============================================================================
# ORBITAL & SAFETY MODELS
# =============================================================================

class OrbitalPosition(BaseModel):
    """Satellite position from SGP4 propagation"""
    timestamp: datetime
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude_km: float = Field(..., ge=0)
    velocity_kms: float = Field(..., ge=0)
    ground_track: List[tuple] = Field(default_factory=list, description="[(lat, lon), ...]")


class SafetyAssessment(BaseModel):
    """Safety guard agent evaluation"""
    is_safe: bool
    collision_risk: float = Field(..., ge=0, le=1)
    power_budget_ok: bool
    thermal_constraints_ok: bool
    attitude_constraints_ok: bool
    cascade_failure_risk: str = Field(..., pattern="^(none|low|medium|high)$")
    blocking_satellites: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class PopulationExposure(BaseModel):
    """Dasymetric Population Mapping results"""
    total_exposed: int
    max_density_per_km2: float
    risk_zones: List[Dict[str, Any]]
    ground_footprint_km2: float
    affected_cities: List[str]


# =============================================================================
# AGENT COMMUNICATION LOGS
# =============================================================================

class AgentMessage(BaseModel):
    """Message from an agent in the system"""
    agent_name: str
    message_type: str = Field(..., pattern="^(thinking|action|result|warning|error)$")
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# =============================================================================
# MISSION STATE (LangGraph TypedDict)
# =============================================================================

class MissionState(TypedDict):
    """
    Central state container for the LangGraph workflow.
    All agents read from and write to this state.
    """
    # Input Streams
    telemetry_stream: Annotated[List[TelemetryPoint], operator.add]
    tle_line1: str
    tle_line2: str
    
    # Context
    manual_context: Annotated[List[str], operator.add]
    operator_notes: str
    
    # Agent Outputs
    fault_diagnosis: Optional[FaultDiagnosis]
    anomaly_detection: Optional[AnomalyDetection]
    recovery_script: Optional[RecoveryScript]
    safety_assessment: Optional[SafetyAssessment]
    population_exposure: Optional[PopulationExposure]
    orbital_position: Optional[OrbitalPosition]
    
    # HITL (Human-in-the-Loop)
    operator_approval: Optional[bool]
    operator_rejection_reason: Optional[str]
    
    # System State
    agent_messages: Annotated[List[AgentMessage], operator.add]
    workflow_status: str  # "monitoring", "diagnosing", "recovering", "halted"
    health_score: float  # 0-100 stable PINN-filtered score
    
    # Execution tracking
    recovery_executed: bool
    execution_results: Optional[Dict[str, Any]]
    ignored_faults: Annotated[List[str], operator.add]
    
    # JIT Mission Recovery Fields
    nasa_citations: Optional[List[Dict[str, Any]]]
    jit_sop_context: Optional[str]
    reasoning_logs: Annotated[List[str], operator.add]


def create_initial_state(tle_line1: str, tle_line2: str) -> MissionState:
    """Initialize a fresh mission state"""
    return MissionState(
        telemetry_stream=[],
        tle_line1=tle_line1,
        tle_line2=tle_line2,
        manual_context=[],
        operator_notes="",
        fault_diagnosis=None,
        anomaly_detection=None,
        recovery_script=None,
        safety_assessment=None,
        population_exposure=None,
        orbital_position=None,
        operator_approval=None,
        operator_rejection_reason=None,
        agent_messages=[],
        workflow_status="monitoring",
        health_score=100.0,
        recovery_executed=False,
        execution_results=None,
        ignored_faults=[],
        nasa_citations=None,
        jit_sop_context=None,
        reasoning_logs=[]
    )