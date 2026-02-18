"""
FastAPI Main Application
ASTRARAKSHAK Mission Control API with Live Data Integration
"""
import os
import json
import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi.responses import StreamingResponse
import io

from src.services.sop_generator import sop_generator
from src.services.dynamic_config import config_service
from src.api import config_routes
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from models.state import (
    MissionState, TelemetryPoint, AgentMessage,
    create_initial_state, RecoveryScript, SafetyAssessment
)
from services.orbit_propagator import create_leo_satellite_tle, SGP4Propagator
from services.live_data import LiveDataManager


# Global state
app_state = {
    'live_data': None,
    'orchestrator': None,
    'current_state': None,
    'connected_clients': [],
    'simulation_running': False,
    'message_history': []
}


# Pydantic models for API
class ApprovalRequest(BaseModel):
    approved: bool
    reason: Optional[str] = ""


class FaultInjectionRequest(BaseModel):
    fault_type: str
    params: Optional[dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    print("=" * 60)
    print("🚀 ASTRARAKSHAK MISSION CONTROL - INITIALIZING")
    print("=" * 60)

    # Initialize dynamic configuration service FIRST
    print("\n⚙️  Initializing Dynamic Configuration Service...")
    await config_service.initialize()
    print(f"✅ Configuration loaded: {len(config_service.get_config())} sections")

    # Initialize live data manager (CelesTrak + NOAA)
    print("\n📡 Initializing Live Data Feeds...")
    mission_config = config_service.get_config('mission')
    catalog_id = mission_config.get('default_catalog_id', 25544)
    app_state['live_data'] = LiveDataManager(catalog_id=catalog_id)
    await app_state['live_data'].start()
    
    # Wait for initial data
    await asyncio.sleep(3)
    
    # Get TLE from live data or fallback
    tle_data = app_state['live_data'].get_current_tle()
    if tle_data:
        print(f"✅ Using LIVE TLE: {tle_data.satellite_name}")
        tle_line1 = tle_data.line1
        tle_line2 = tle_data.line2
    else:
        print("⚠️ Using fallback TLE")
        tle_line1, tle_line2 = create_leo_satellite_tle("ASTRARAKSHAK-1")
    
    # Import orchestrator after we have TLE
    from agents.orchestrator import AgenticOrchestrator
    
    app_state['orchestrator'] = AgenticOrchestrator(tle_line1, tle_line2)
    app_state['current_state'] = create_initial_state(tle_line1, tle_line2)
    
    # Check if we have space weather
    weather = app_state['live_data'].get_current_weather()
    if weather:
        print(f"✅ Space Weather: Kp={weather.kp_index}, Wind={weather.solar_wind_speed} km/s")
    
    print("\n" + "=" * 60)
    print("✅ ASTRARAKSHAK READY")
    print("=" * 60)
    
    yield
    
    # Shutdown
    print("🛑 Shutting down ASTRARAKSHAK...")
    app_state['simulation_running'] = False
    if app_state['live_data']:
        await app_state['live_data'].stop()


# Create FastAPI app
app = FastAPI(
    title="ASTRARAKSHAK API",
    description="Agentic Self-Healing Satellite Orchestrator with Live Data - Fully Dynamic Configuration",
    version="2.0.0",
    lifespan=lifespan
)

# Include dynamic configuration routes
app.include_router(config_routes.router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """System health check with live data status"""
    live_data = app_state.get('live_data')
    weather = live_data.get_current_weather() if live_data else None
    tle = live_data.get_current_tle() if live_data else None
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "simulation_running": app_state['simulation_running'],
        "live_data": {
            "tle_fetched": tle is not None,
            "satellite_name": tle.satellite_name if tle else None,
            "weather_fetched": weather is not None,
            "kp_index": weather.kp_index if weather else None,
            "solar_wind_speed": weather.solar_wind_speed if weather else None
        }
    }


@app.get("/telemetry/current")
async def get_current_telemetry():
    """Get current telemetry"""
    if not app_state['current_state'] or not app_state['current_state']['telemetry_stream']:
        raise HTTPException(status_code=404, detail="No telemetry available")
    
    return app_state['current_state']['telemetry_stream'][-1]


@app.get("/space-weather")
async def get_space_weather():
    """Get current space weather from NOAA"""
    live_data = app_state.get('live_data')
    if not live_data:
        raise HTTPException(status_code=503, detail="Live data not initialized")
    
    weather = live_data.get_current_weather()
    if not weather:
        raise HTTPException(status_code=503, detail="Space weather data not available")
    
    return {
        "timestamp": weather.timestamp.isoformat(),
        "kp_index": weather.kp_index,
        "solar_wind_speed": weather.solar_wind_speed,
        "solar_wind_density": weather.solar_wind_density,
        "magnetic_field_bz": weather.magnetic_field_bz,
        "alert_level": weather.alert_level,
        "stress_factor": live_data.get_environmental_stress_factor()
    }


@app.get("/tle")
async def get_tle():
    """Get current TLE from CelesTrak"""
    live_data = app_state.get('live_data')
    if not live_data:
        raise HTTPException(status_code=503, detail="Live data not initialized")
    
    tle = live_data.get_current_tle()
    if not tle:
        raise HTTPException(status_code=503, detail="TLE data not available")
    
    return {
        "satellite_name": tle.satellite_name,
        "catalog_number": tle.catalog_number,
        "epoch": tle.epoch.isoformat(),
        "fetched_at": tle.fetched_at.isoformat(),
        "line1": tle.line1,
        "line2": tle.line2
    }


@app.get("/orbit/position")
async def get_orbital_position():
    """Get current orbital position"""
    if not app_state['current_state'] or not app_state['current_state']['orbital_position']:
        raise HTTPException(status_code=404, detail="No position data")
    
    pos = app_state['current_state']['orbital_position']
    return {
        "timestamp": pos.timestamp.isoformat(),
        "latitude": pos.latitude,
        "longitude": pos.longitude,
        "altitude_km": pos.altitude_km,
        "velocity_kms": pos.velocity_kms
    }


@app.get("/state")
async def get_current_state():
    """Get full mission state"""
    if not app_state['current_state']:
        raise HTTPException(status_code=404, detail="No state available")
    
    state = app_state['current_state']
    live_data = app_state.get('live_data')
    weather = live_data.get_current_weather() if live_data else None
    
    return {
        "workflow_status": state['workflow_status'],
        "health_score": state['health_score'],
        "fault": state['fault_diagnosis']['fault_type'] if state['fault_diagnosis'] else None,
        "recovery_pending": state['workflow_status'] == 'awaiting_approval' and state['recovery_script'] is not None,
        "operator_approval": state['operator_approval'],
        "recovery_executed": state['recovery_executed'],
        "space_weather": {
            "kp_index": weather.kp_index,
            "solar_wind_speed": weather.solar_wind_speed,
            "alert_level": weather.alert_level
        } if weather else None
    }


@app.post("/fault/inject")
async def inject_fault(request: FaultInjectionRequest):
    """Inject a fault for testing - uses dynamic configuration"""
    if not app_state['orchestrator']:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Get fault configuration from dynamic config
    from src.services.dynamic_config import config_service
    fault_config = config_service.get_fault_type(request.fault_type)
    
    # Merge request params with default params from config
    params = {}
    if fault_config and 'parameters' in fault_config:
        params.update(fault_config['parameters'])
    if request.params:
        params.update(request.params)
    
    # Set default params based on fault type if not in config
    if not fault_config:
        if request.fault_type == 'thermal_anomaly' and 'offset' not in params:
            params['offset'] = 40
        elif request.fault_type == 'voltage_drop' and 'factor' not in params:
            params['factor'] = 0.75
        elif request.fault_type == 'battery_fault' and 'discharge_rate' not in params:
            params['discharge_rate'] = 0.95
            params['voltage_factor'] = 0.85
    
    # Get satellite ID from mission config or use default
    mission_config = config_service.get_config('mission')
    satellite_id = mission_config.get('satellite_id', 'ASTRARAKSHAK-01')
    
    # Inject the fault
    app_state['orchestrator'].telemetry_engine.set_fault_injection(satellite_id, request.fault_type, params)
    
    # Add to active faults list
    if app_state['current_state']:
        if 'active_faults' not in app_state['current_state']:
            app_state['current_state']['active_faults'] = []
        if request.fault_type not in app_state['current_state']['active_faults']:
            app_state['current_state']['active_faults'].append(request.fault_type)
    
    print(f"⚡ FAULT INJECTED: {request.fault_type} on {satellite_id}")
    
    return {
        "status": "fault_injected",
        "fault_type": request.fault_type,
        "satellite_id": satellite_id,
        "params": params,
        "config_based": fault_config is not None
    }


@app.post("/simulation/solar-flare")
async def trigger_solar_flare(active: bool = True):
    """Debug endpoint to simulate a high-stress solar flare event"""
    factor = 2.5 if active else None
    if app_state.get('live_data'):
        app_state['live_data'].set_stress_override(factor)
    return {"status": "success", "stress_factor": factor or "real-time"}


@app.get("/fault/types")
async def get_available_fault_types():
    """Get all available fault types from dynamic configuration"""
    from src.services.dynamic_config import config_service
    faults_config = config_service.get_config('faults')
    return {
        "status": "success",
        "fault_types": faults_config.get('types', []),
        "injection_enabled": faults_config.get('injection_enabled', True)
    }


@app.get("/fault/active")
async def get_active_faults():
    """Get currently active faults"""
    active_faults = []
    if app_state['current_state']:
        active_faults = app_state['current_state'].get('active_faults', [])
    
    return {
        "status": "success",
        "active_faults": active_faults,
        "count": len(active_faults)
    }

@app.post("/fault/clear")
async def clear_faults():
    """Clear all injected faults"""
    if not app_state['orchestrator']:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Clear all fault injections
    app_state['orchestrator'].telemetry_engine.reset_simulation()
    
    # Clear active faults from state
    if app_state['current_state']:
        app_state['current_state']['active_faults'] = []
        # Clear fault diagnosis if present
        if app_state['current_state'].get('fault_diagnosis'):
            app_state['current_state']['fault_diagnosis'] = None
        # Reset workflow if in fault state
        if app_state['current_state'].get('workflow_status') in ['crisis', 'diagnosing', 'recovering']:
            app_state['current_state']['workflow_status'] = 'monitoring'
    
    print("✅ All faults cleared - System returned to normal")
    
    # Broadcast state update to all connected clients
    await broadcast_state_update()
    
    return {
        "status": "faults_cleared",
        "timestamp": datetime.utcnow().isoformat(),
        "active_faults": []
    }


@app.post("/simulation/start")
async def start_simulation(background_tasks: BackgroundTasks):
    """Start continuous simulation"""
    if app_state['simulation_running']:
        return {"status": "already_running"}
    
    app_state['simulation_running'] = True
    background_tasks.add_task(simulation_loop)
    
    print("▶️ Simulation started")
    return {"status": "simulation_started"}


@app.post("/simulation/stop")
async def stop_simulation():
    """Stop continuous simulation"""
    app_state['simulation_running'] = False
    print("⏹️ Simulation stopped")
    return {"status": "simulation_stopped"}


@app.post("/recover/approve")
async def approve_recovery(request: ApprovalRequest):
    """Submit operator approval for recovery"""
    if not app_state['orchestrator'] or not app_state['current_state']:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    app_state['current_state'] = app_state['orchestrator'].submit_operator_approval(
        app_state['current_state'],
        request.approved,
        request.reason
    )
    
    if request.approved:
        app_state['current_state'] = app_state['orchestrator'].run_step(app_state['current_state'])
    
    await broadcast_state_update()
    
    return {
        "status": "approved" if request.approved else "rejected",
        "workflow_status": app_state['current_state']['workflow_status']
    }


async def simulation_loop():
    """Background simulation loop with live data"""
    while app_state['simulation_running']:
        try:
            if app_state['orchestrator'] and app_state['current_state']:
                # Get environmental stress from live NOAA data
                env_stress = 1.0
                if app_state.get('live_data'):
                    env_stress = app_state['live_data'].get_environmental_stress_factor()
                
                app_state['current_state'] = await asyncio.to_thread(
                    app_state['orchestrator'].run_step,
                    app_state['current_state'],
                    env_stress
                )
                
                # Broadcast update
                await broadcast_state_update()
                
            await asyncio.sleep(2)
        except Exception as e:
            print(f"⚠️ Simulation error: {e}")
            await asyncio.sleep(5)


async def broadcast_state_update():
    """Broadcast state update with live space weather"""
    if not app_state['current_state']:
        return
    
    state = app_state['current_state']
    live_data = app_state.get('live_data')
    weather = live_data.get_current_weather() if live_data else None
    
    recovery_pending = (state['workflow_status'] == 'awaiting_approval' and 
                       state['recovery_script'] is not None and 
                       state.get('operator_approval') is None)
    
    message = {
        "type": "state_update",
        "timestamp": datetime.utcnow().isoformat(),
        "telemetry": {
            "voltage": state['telemetry_stream'][-1].voltage if state['telemetry_stream'] else None,
            "current": state['telemetry_stream'][-1].current if state['telemetry_stream'] else None,
            "temperature": state['telemetry_stream'][-1].temperature if state['telemetry_stream'] else None,
            "battery_soc": state['telemetry_stream'][-1].battery_soc if state['telemetry_stream'] else None,
            "battery_soh": state['telemetry_stream'][-1].battery_soh if state['telemetry_stream'] else None,
            "solar_flux": state['telemetry_stream'][-1].solar_flux if state['telemetry_stream'] else None,
            "torque": {
                "x": state['telemetry_stream'][-1].torque_x,
                "y": state['telemetry_stream'][-1].torque_y,
                "z": state['telemetry_stream'][-1].torque_z
            } if state['telemetry_stream'] else None,
        } if state['telemetry_stream'] else None,
        "position": {
            "lat": state['orbital_position'].latitude,
            "lon": state['orbital_position'].longitude,
            "alt": state['orbital_position'].altitude_km,
            "velocity": state['orbital_position'].velocity_kms
        } if state['orbital_position'] else None,
        "health_score": state['health_score'],
        "workflow_status": state['workflow_status'],
        "fault": state['fault_diagnosis']['fault_type'] if state['fault_diagnosis'] else None,
        "fault_details": state['fault_diagnosis'] if state['fault_diagnosis'] else None,
        "recovery_pending": recovery_pending,
        "recovery_script": {
            "script_id": state['recovery_script'].script_id,
            "population_at_risk": state['recovery_script'].population_at_risk,
            "steps": [step.dict() for step in state['recovery_script'].steps] if state['recovery_script'] else []
        } if state['recovery_script'] else None,
        "population_risk": {
            "total_exposed": state['population_exposure'].total_exposed if state['population_exposure'] else 0,
            "max_density": state['population_exposure'].max_density_per_km2 if state['population_exposure'] else 0,
            "risk_zones": state['population_exposure'].risk_zones if state['population_exposure'] else [],
            "footprint": state['population_exposure'].ground_footprint_km2 if state['population_exposure'] else 0
        } if state['population_exposure'] else None,
        "space_weather": {
            "kp_index": weather.kp_index if weather else 0,
            "solar_wind_speed": weather.solar_wind_speed if weather else 400,
            "solar_wind_density": weather.solar_wind_density if weather else 5.0,
            "magnetic_field_bz": weather.magnetic_field_bz if weather else 0.0,
            "alert_level": weather.alert_level if weather else "unknown"
        },
        "environmental_stress": live_data.get_environmental_stress_factor() if live_data else 1.0,
        "reasoning_logs": state.get('reasoning_logs', [])[-15:],
        "active_sop": state.get('jit_sop_context'),
        "nasa_citations": state.get('nasa_citations', []),
        "active_faults": state.get('active_faults', []),
        "messages": [{
            "agent": msg.agent_name,
            "type": msg.message_type,
            "content": msg.content,
            "timestamp": msg.timestamp.isoformat()
        } for msg in state['agent_messages'][-10:]]
    }
    
    # Send to connected clients
    disconnected = []
    for client in app_state['connected_clients']:
        try:
            await client.send_json(message)
        except:
            disconnected.append(client)
    
    for client in disconnected:
        if client in app_state['connected_clients']:
            app_state['connected_clients'].remove(client)


@app.post("/api/sop/generate")
async def generate_sop_document_api(request: Dict[str, Any]):
    """
    Generate a comprehensive SOP document for a fault type
    Returns structured SOP data with all procedures
    """
    try:
        fault_type = request.get("fault_type", "generic")
        document_id = request.get("document_id", "unknown")
        document_title = request.get("title", "NASA Technical Document")
        document_abstract = request.get("abstract", "No abstract available")
        center = request.get("center", "NASA")
        authors = request.get("authors", [])
        published_date = request.get("published_date", "Unknown")
        ntrs_url = request.get("ntrs_url", "")
        pdf_url = request.get("pdf_url")
        
        # Get JIT context from current state if available
        extracted_text = None
        if app_state.get('current_state'):
            extracted_text = app_state['current_state'].get('jit_sop_context')
            
        # Generate the SOP document
        document = await sop_generator.generate_sop_document(
            fault_type=fault_type,
            nasa_document_id=document_id,
            document_title=document_title,
            document_abstract=document_abstract,
            center=center,
            authors=authors,
            published_date=published_date,
            ntrs_url=ntrs_url,
            pdf_url=pdf_url,
            extracted_text=extracted_text
        )
        
        # Convert to dict for JSON response
        return {
            "id": document.id,
            "title": document.title,
            "abstract": document.abstract,
            "authors": document.authors,
            "center": document.center,
            "published_date": document.published_date,
            "ntrs_url": document.ntrs_url,
            "pdf_url": document.pdf_url,
            "subject_categories": document.subject_categories,
            "keywords": document.keywords,
            "procedures": [
                {
                    "id": proc.id,
                    "title": proc.title,
                    "description": proc.description,
                    "estimated_duration": proc.estimated_duration,
                    "applicable_subsystems": proc.applicable_subsystems,
                    "revision_date": proc.revision_date,
                    "prerequisites": proc.prerequisites,
                    "safety_warnings": proc.safety_warnings,
                    "steps": [
                        {
                            "step_number": step.step_number,
                            "action": step.action,
                            "parameter": step.parameter,
                            "verification": step.verification,
                            "rollback": step.rollback,
                            "timeout_seconds": step.timeout_seconds
                        }
                        for step in proc.steps
                    ]
                }
                for proc in document.procedures
            ]
        }
    except Exception as e:
        print(f"⚠️ SOP generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sop/download/{document_id}")
async def download_sop_document_api(document_id: str, format: str = "txt"):
    """
    Download SOP document as PDF or text file
    """
    try:
        document = sop_generator.get_document(document_id)
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if format == "txt":
            content = sop_generator.generate_pdf_content(document)
            return StreamingResponse(
                io.BytesIO(content),
                media_type="text/plain",
                headers={
                    "Content-Disposition": f"attachment; filename=SOP_{document_id}.txt"
                }
            )
        else:
            raise HTTPException(status_code=400, detail=f"Format '{format}' not supported. Use 'txt'")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠️ SOP download failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates"""
    await websocket.accept()
    app_state['connected_clients'].append(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in app_state['connected_clients']:
            app_state['connected_clients'].remove(websocket)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)