"""
Dynamic Configuration API Routes
Provides endpoints for fetching and updating configuration
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional
from pydantic import BaseModel
import logging

from ..services.dynamic_config import config_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/config", tags=["configuration"])

class ConfigUpdateRequest(BaseModel):
    section: str
    values: Dict[str, Any]

class FaultTypeCreate(BaseModel):
    id: str
    name: str
    category: str
    severity: str
    description: str
    auto_recoverable: bool = False
    parameters: Dict[str, Any] = {}

class SubsystemCreate(BaseModel):
    id: str
    name: str
    category: str
    health_calculation: str
    icon: str
    weight: float
    parameters: Dict[str, Any] = {}

@router.get("/")
async def get_all_config():
    """Get all configuration - fully dynamic, nothing hardcoded"""
    try:
        config = config_service.get_config()
        return {
            "status": "success",
            "timestamp": config_service._last_update.isoformat() if config_service._last_update else None,
            "config": config
        }
    except Exception as e:
        logger.error(f"Failed to get configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section}")
async def get_config_section(section: str):
    """Get specific configuration section"""
    try:
        config = config_service.get_config(section)
        if not config:
            raise HTTPException(status_code=404, detail=f"Section '{section}' not found")
        
        return {
            "status": "success",
            "section": section,
            "config": config
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get config section {section}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/update")
async def update_configuration(request: ConfigUpdateRequest):
    """Update configuration dynamically"""
    try:
        updated = config_service.update_config(request.section, request.values)
        return {
            "status": "success",
            "section": request.section,
            "updated_config": updated
        }
    except Exception as e:
        logger.error(f"Failed to update configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/refresh")
async def refresh_configuration():
    """Refresh configuration from all sources"""
    try:
        config = await config_service.refresh()
        return {
            "status": "success",
            "message": "Configuration refreshed from all sources",
            "config": config
        }
    except Exception as e:
        logger.error(f"Failed to refresh configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Fault Types API
@router.get("/faults/types")
async def get_fault_types():
    """Get all available fault types - dynamically configured"""
    try:
        faults_config = config_service.get_config('faults')
        return {
            "status": "success",
            "fault_types": faults_config.get('types', []),
            "injection_enabled": faults_config.get('injection_enabled', True)
        }
    except Exception as e:
        logger.error(f"Failed to get fault types: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/faults/types")
async def create_fault_type(fault: FaultTypeCreate):
    """Create a new fault type dynamically"""
    try:
        fault_config = fault.dict()
        config_service.add_fault_type(fault_config)
        
        return {
            "status": "success",
            "message": f"Fault type '{fault.id}' created",
            "fault": fault_config
        }
    except Exception as e:
        logger.error(f"Failed to create fault type: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/faults/types/{fault_id}")
async def delete_fault_type(fault_id: str):
    """Delete a fault type"""
    try:
        config_service.remove_fault_type(fault_id)
        return {
            "status": "success",
            "message": f"Fault type '{fault_id}' removed"
        }
    except Exception as e:
        logger.error(f"Failed to delete fault type: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/faults/types/{fault_id}")
async def get_fault_type(fault_id: str):
    """Get specific fault type"""
    try:
        fault = config_service.get_fault_type(fault_id)
        if not fault:
            raise HTTPException(status_code=404, detail=f"Fault type '{fault_id}' not found")
        
        return {
            "status": "success",
            "fault": fault
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get fault type: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Subsystems API
@router.get("/subsystems")
async def get_subsystems():
    """Get all subsystem configurations - dynamically configured"""
    try:
        subsystems = config_service.get_config('subsystems')
        return {
            "status": "success",
            "subsystems": subsystems
        }
    except Exception as e:
        logger.error(f"Failed to get subsystems: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/subsystems")
async def create_subsystem(subsystem: SubsystemCreate):
    """Create a new subsystem dynamically"""
    try:
        subsystems = config_service.get_config('subsystems')
        subsystem_config = subsystem.dict()
        subsystems.append(subsystem_config)
        config_service.update_config('subsystems', subsystems)
        
        return {
            "status": "success",
            "message": f"Subsystem '{subsystem.id}' created",
            "subsystem": subsystem_config
        }
    except Exception as e:
        logger.error(f"Failed to create subsystem: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/subsystems/{subsystem_id}")
async def get_subsystem(subsystem_id: str):
    """Get specific subsystem"""
    try:
        subsystem = config_service.get_subsystem(subsystem_id)
        if not subsystem:
            raise HTTPException(status_code=404, detail=f"Subsystem '{subsystem_id}' not found")
        
        return {
            "status": "success",
            "subsystem": subsystem
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get subsystem: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Telemetry Configuration API
@router.get("/telemetry")
async def get_telemetry_config():
    """Get telemetry configuration - all thresholds and parameters"""
    try:
        telemetry = config_service.get_config('telemetry')
        return {
            "status": "success",
            "telemetry_config": telemetry
        }
    except Exception as e:
        logger.error(f"Failed to get telemetry config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Space Weather Configuration API
@router.get("/space-weather")
async def get_space_weather_config():
    """Get space weather thresholds and configuration"""
    try:
        sw_config = config_service.get_config('space_weather')
        return {
            "status": "success",
            "space_weather_config": sw_config
        }
    except Exception as e:
        logger.error(f"Failed to get space weather config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Mission Configuration API
@router.get("/mission")
async def get_mission_config():
    """Get mission configuration - name, satellite, etc."""
    try:
        mission = config_service.get_config('mission')
        return {
            "status": "success",
            "mission_config": mission
        }
    except Exception as e:
        logger.error(f"Failed to get mission config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# UI Configuration API
@router.get("/ui")
async def get_ui_config():
    """Get UI configuration - themes, colors, refresh rates"""
    try:
        ui = config_service.get_config('ui')
        return {
            "status": "success",
            "ui_config": ui
        }
    except Exception as e:
        logger.error(f"Failed to get UI config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# NASA NTRS Configuration API
@router.get("/nasa-ntrs")
async def get_nasa_ntrs_config():
    """Get NASA NTRS configuration and query templates"""
    try:
        ntrs = config_service.get_config('nasa_ntrs')
        return {
            "status": "success",
            "nasa_ntrs_config": ntrs
        }
    except Exception as e:
        logger.error(f"Failed to get NASA NTRS config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Population Risk Configuration API
@router.get("/population-risk")
async def get_population_risk_config():
    """Get population risk configuration"""
    try:
        risk = config_service.get_config('population_risk')
        return {
            "status": "success",
            "population_risk_config": risk
        }
    except Exception as e:
        logger.error(f"Failed to get population risk config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Health Check
@router.get("/health")
async def config_health_check():
    """Check configuration service health"""
    try:
        config_count = len(config_service.get_config())
        return {
            "status": "healthy",
            "config_sections": config_count,
            "last_update": config_service._last_update.isoformat() if config_service._last_update else None
        }
    except Exception as e:
        logger.error(f"Config health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
