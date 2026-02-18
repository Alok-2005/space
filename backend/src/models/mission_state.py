"""
Mission State Models
Pydantic models for mission data structures
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

class FaultType(str, Enum):
    BATTERY_DEGRADATION = "battery_degradation"
    THERMAL_ANOMALY = "thermal_anomaly"
    ATTITUDE_CONTROL = "attitude_control_failure"
    POWER_SYSTEM = "power_system_fault"
    RADIATION_INDUCED = "radiation_induced"
    COMMUNICATION = "communication_loss"
    REACTION_WHEEL = "reaction_wheel_jitter"
    SOLAR_PANEL = "solar_panel_degradation"

class RecoveryStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    AWAITING_AUTHORIZATION = "awaiting_authorization"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"

class TelemetryPoint(BaseModel):
    """Single telemetry measurement"""
    timestamp: datetime
    satellite_id: str
    voltage: float
    current: float
    temperature: float
    battery_soc: float
    battery_soh: float
    solar_flux: float
    torque_x: float = 0.0
    torque_y: float = 0.0
    torque_z: float = 0.0

class RecoveryStep(BaseModel):
    """Single step in recovery procedure"""
    step_number: int
    action: str
    description: str
    safety_check: Optional[str] = None
    expected_outcome: Optional[str] = None
    estimated_duration_seconds: int = 30

class RecoveryPlan(BaseModel):
    """Complete recovery plan"""
    mission_id: str
    procedure_name: str
    fault_type: FaultType
    steps: List[RecoveryStep]
    requires_authorization: bool = True
    estimated_total_duration_seconds: int = 0
    safety_warnings: List[str] = []

class MissionState(BaseModel):
    """Complete mission state"""
    mission_id: str
    satellite_id: str
    fault_type: FaultType
    fault_description: str
    discovery_query: str = ""
    memory_mapped_docs: List[Dict] = []
    validated_fix_sequence: List[RecoveryStep] = []
    recovery_status: RecoveryStatus = RecoveryStatus.PENDING
    operator_approval: Optional[bool] = None
    execution_log: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = {}
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
