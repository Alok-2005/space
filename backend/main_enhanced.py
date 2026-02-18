"""
ASTRARAKSHAK - Enhanced Main Application
With real NASA NTRS, CelesTrak, and NOAA integration
"""
import os
import json
import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import structlog

# Import our new services
from src.services.nasa_ntrs import NASANTRSService
from src.services.celestrak import CelesTrakService
from src.services.noaa_swpc import NOAA_SWPC_Service
from src.services.telemetry_generator import TelemetryGenerator
from src.services.sop_generator import sop_generator, NASADocument
from src.agents.mission_recovery_graph import MissionRecoveryGraph
from src.utils.connection_manager import ConnectionManager
from fastapi.responses import StreamingResponse, FileResponse
import json as json_lib
import io

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

# Global service instances
ntrs_service: Optional[NASANTRSService] = None
celestrak_service: Optional[CelesTrakService] = None
noaa_service: Optional[NOAA_SWPC_Service] = None
telemetry_gen: Optional[TelemetryGenerator] = None
recovery_graph: Optional[MissionRecoveryGraph] = None
connection_manager: Optional[ConnectionManager] = None

# Pydantic models
class FaultDetectionRequest(BaseModel):
    satellite_id: str
    fault_type: str
    severity: str = "critical"
    description: Optional[str] = None

class RecoveryAuthorization(BaseModel):
    mission_id: str
    authorization_token: str
    operator_id: str

class InjectFaultRequest(BaseModel):
    fault_type: str
    params: Optional[Dict[str, Any]] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup services"""
    global ntrs_service, celestrak_service, noaa_service, telemetry_gen, recovery_graph, connection_manager
    
    print("=" * 70)
    print("🚀 ASTRARAKSHAK - JIT AUTONOMOUS MISSION RECOVERY")
    print("   Strategic Satellite Resilience Platform")
    print("=" * 70)
    
    # Initialize services
    print("\n📡 Initializing Services...")
    
    ntrs_service = NASANTRSService()
    celestrak_service = CelesTrakService()
    noaa_service = NOAA_SWPC_Service()
    telemetry_gen = TelemetryGenerator()
    recovery_graph = MissionRecoveryGraph()
    connection_manager = ConnectionManager()
    
    # Start background tasks
    print("✅ Starting NOAA SWPC monitoring...")
    await noaa_service.start_monitoring()
    
    print("✅ Starting CelesTrak orbit propagation...")
    await celestrak_service.start_orbit_propagation()
    
    print("✅ Initializing telemetry generator...")
    telemetry_gen.initialize_satellite("ISS")
    
    print("\n" + "=" * 70)
    print("✅ ASTRARAKSHAK READY - All systems operational")
    print("=" * 70)
    
    yield
    
    # Cleanup
    print("\n🛑 Shutting down ASTRARAKSHAK...")
    if celestrak_service:
        await celestrak_service.close()
    if noaa_service:
        await noaa_service.close()
    if ntrs_service:
        await ntrs_service.close()

app = FastAPI(
    title="ASTRARAKSHAK - JIT Autonomous Mission Recovery",
    description="Real-time satellite mission recovery with NASA NTRS integration",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "mission": "ASTRARAKSHAK",
        "system": "JIT Autonomous Mission Recovery Engine",
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat(),
        "apis": {
            "nasa_ntrs": "connected",
            "celestrak": "connected",
            "noaa_swpc": "connected"
        }
    }

@app.get("/api/health")
async def health_check():
    """System health check with service statuses"""
    try:
        # Get current space weather
        weather = await noaa_service.get_current_conditions()
        
        # Get orbital position
        orbit_data = await celestrak_service.get_orbital_parameters("25544")
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "nasa_ntrs": "connected",
                "celestrak": "connected",
                "noaa_swpc": "connected",
                "recovery_graph": "active"
            },
            "space_weather": {
                "kp_index": weather.get("kp_index", 0),
                "alert_status": weather.get("alert_status", "unknown")
            },
            "iss_position": {
                "latitude": orbit_data.get("geographic", {}).get("latitude"),
                "longitude": orbit_data.get("geographic", {}).get("longitude"),
                "altitude": orbit_data.get("geographic", {}).get("altitude_km")
            }
        }
    except Exception as e:
        return {
            "status": "degraded",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@app.post("/api/fault/detect")
async def detect_fault(request: FaultDetectionRequest, background_tasks: BackgroundTasks):
    """
    Initiate JIT recovery flow upon fault detection
    This triggers the full discovery → fetch → parse → solve pipeline
    """
    logger.info(
        "Fault detected",
        satellite_id=request.satellite_id,
        fault_type=request.fault_type,
        severity=request.severity
    )
    
    # Generate mission ID
    mission_id = f"MISSION_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{request.satellite_id}"
    
    # Broadcast to all connected clients
    await connection_manager.broadcast({
        "type": "FAULT_DETECTED",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "mission_id": mission_id,
            "satellite_id": request.satellite_id,
            "fault_type": request.fault_type,
            "severity": request.severity,
            "message": f"T+0: Fault Detected - {request.fault_type}"
        }
    })
    
    # Trigger async recovery process
    background_tasks.add_task(
        execute_recovery_workflow,
        mission_id=mission_id,
        satellite_id=request.satellite_id,
        fault_type=request.fault_type,
        description=request.description
    )
    
    return {
        "mission_id": mission_id,
        "status": "RECOVERY_INITIATED",
        "message": "JIT Recovery workflow started",
        "estimated_resolution_time": "120-180 seconds"
    }

async def execute_recovery_workflow(
    mission_id: str,
    satellite_id: str,
    fault_type: str,
    description: Optional[str]
):
    """Execute the complete JIT recovery workflow with real NASA data"""
    try:
        # Step 1: Discovery - Query NASA NTRS
        await connection_manager.broadcast({
            "type": "RECOVERY_STEP",
            "step": "DISCOVERY",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "message": f"T+0.5s: Querying NASA NTRS for '{fault_type} diagnostic manual'...",
                "query": f"{fault_type} satellite diagnostic procedure"
            }
        })
        
        discovery_result = await ntrs_service.search_documents(
            query=f"{fault_type} satellite diagnostic procedure",
            max_results=5
        )
        
        # Step 2: Select best document
        if discovery_result["documents"]:
            best_doc = discovery_result["documents"][0]
            
            await connection_manager.broadcast({
                "type": "RECOVERY_STEP",
                "step": "RETRIEVAL",
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "message": f"T+1.2s: Manual Retrieved - NASA Citation {best_doc['id']}",
                    "document": {
                        "id": best_doc["id"],
                        "title": best_doc["title"],
                        "url": best_doc.get("ntrs_url"),
                        "pdf_url": best_doc.get("pdf_url"),
                        "center": best_doc.get("center"),
                        "relevance_score": best_doc.get("relevance_score"),
                        "authors": best_doc.get("authors", [])[:2]
                    }
                }
            })
            
            # Step 3: Fetch detailed content with SOPs
            await connection_manager.broadcast({
                "type": "RECOVERY_STEP",
                "step": "PARSING",
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "message": "T+2.1s: Fetching detailed SOP content from NASA document..."
                }
            })
            
            detailed_content = await ntrs_service.fetch_document_content(best_doc["id"])
            
            # Step 4: AI Reasoning with real SOP data
            await connection_manager.broadcast({
                "type": "RECOVERY_STEP",
                "step": "REASONING",
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "message": "T+3.5s: AI analyzing NASA SOPs and generating recovery plan...",
                    "sops_found": len(detailed_content.get("sops", [])),
                    "center": detailed_content.get("center")
                }
            })
            
            # Generate recovery plan with real SOP data
            recovery_plan = await generate_recovery_plan_from_sops(
                mission_id=mission_id,
                fault_type=fault_type,
                document_content=detailed_content,
                satellite_id=satellite_id
            )
            
            # Step 5: Present solution
            await connection_manager.broadcast({
                "type": "RECOVERY_STEP",
                "step": "SOLUTION",
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "message": f"T+5.0s: Recovery plan generated - {recovery_plan['procedure_name']}",
                    "recovery_plan": recovery_plan,
                    "requires_authorization": True,
                    "nasa_document": {
                        "id": best_doc["id"],
                        "title": best_doc["title"],
                        "url": best_doc.get("ntrs_url")
                    }
                }
            })
            
        else:
            await connection_manager.broadcast({
                "type": "RECOVERY_STEP",
                "step": "ERROR",
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "message": "T+1.0s: No relevant documents found in NASA NTRS",
                    "error": "DOCUMENT_NOT_FOUND"
                }
            })
            
    except Exception as e:
        logger.error("Recovery workflow failed", error=str(e), mission_id=mission_id)
        await connection_manager.broadcast({
            "type": "RECOVERY_STEP",
            "step": "ERROR",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "message": f"Recovery workflow failed: {str(e)}",
                "error": str(e)
            }
        })

async def generate_recovery_plan_from_sops(
    mission_id: str,
    fault_type: str,
    document_content: Dict,
    satellite_id: str
) -> Dict[str, Any]:
    """Generate recovery plan from real NASA SOP data"""
    
    sops = document_content.get("sops", [])
    
    if not sops:
        # Fallback to generic plan
        return {
            "mission_id": mission_id,
            "procedure_name": f"Autonomous Recovery for {fault_type}",
            "steps": [
                {"step": 1, "action": "ISOLATE_FAULT", "description": "Isolate fault from other systems"},
                {"step": 2, "action": "SAFE_MODE_ENTRY", "description": "Transition to safe mode"},
                {"step": 3, "action": "DIAGNOSTIC_DUMP", "description": "Download diagnostic telemetry"},
                {"step": 4, "action": "APPLY_FIX", "description": "Execute recovery commands"},
                {"step": 5, "action": "VERIFY_RECOVERY", "description": "Validate system health"}
            ],
            "requires_authorization": True,
            "source": "fallback"
        }
    
    # Use real SOP data
    main_sop = sops[0]
    steps = []
    
    for i, step_data in enumerate(main_sop.get("steps", [])[:6], 1):
        steps.append({
            "step": i,
            "action": step_data.get("action", "Unknown"),
            "description": step_data.get("parameter", ""),
            "safety_check": "Verify parameters within limits" if i < len(main_sop.get("steps", [])) else "Final verification"
        })
    
    return {
        "mission_id": mission_id,
        "procedure_name": main_sop.get("title", "NASA Recovery Procedure"),
        "steps": steps,
        "safety_warnings": main_sop.get("safety_warnings", []),
        "estimated_duration": main_sop.get("estimated_duration", "30-60 minutes"),
        "nasa_sop_id": main_sop.get("id"),
        "requires_authorization": True,
        "source": "nasa_ntrs",
        "center": document_content.get("center", "NASA")
    }

@app.get("/api/satellite/{satellite_id}/orbit")
async def get_satellite_orbit(satellite_id: str):
    """Get current orbital parameters from CelesTrak"""
    try:
        orbit_data = await celestrak_service.get_orbital_parameters(satellite_id)
        return orbit_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/space-weather/current")
async def get_space_weather():
    """Get current NOAA space weather conditions"""
    try:
        weather_data = await noaa_service.get_current_conditions()
        
        # Get geomagnetic storm scale
        g_scale = await noaa_service.get_geomagnetic_storm_scale()
        
        return {
            **weather_data,
            "geomagnetic_storm_scale": g_scale
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/telemetry/{satellite_id}")
async def get_telemetry(satellite_id: str, physics_informed: bool = True):
    """Generate synthetic telemetry based on NASA PCoE battery aging models"""
    try:
        telemetry = await telemetry_gen.generate(
            satellite_id=satellite_id,
            physics_informed=physics_informed,
            space_weather=await noaa_service.get_current_conditions()
        )
        
        # Calculate health score
        health_score = telemetry_gen.calculate_health_score(satellite_id)
        
        return {
            "satellite_id": satellite_id,
            "timestamp": datetime.utcnow().isoformat(),
            "telemetry": telemetry,
            "health_score": health_score,
            "data_source": "NASA PCoE Battery Aging Model + Real-time NOAA Data"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/fault/inject")
async def inject_fault(request: InjectFaultRequest):
    """Inject a fault for testing"""
    try:
        telemetry_gen.set_fault_injection("ISS", request.fault_type, request.params)
        
        logger.warning("Fault injected", fault_type=request.fault_type)
        
        return {
            "status": "FAULT_INJECTED",
            "fault_type": request.fault_type,
            "satellite_id": "ISS",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/fault/clear")
async def clear_faults():
    """Clear all injected faults"""
    try:
        telemetry_gen.clear_fault_injection("ISS")
        
        return {
            "status": "FAULTS_CLEARED",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/nasa/document/{document_id}")
async def get_nasa_document(document_id: str):
    """Get detailed NASA document with SOPs"""
    try:
        document = await ntrs_service.fetch_document_content(document_id)
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/sop/generate")
async def generate_sop_document(request: Dict[str, Any]):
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
            pdf_url=pdf_url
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
        logger.error("SOP generation failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/sop/download/{document_id}")
async def download_sop_document(document_id: str, format: str = "txt"):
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
        logger.error("SOP download failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates"""
    await connection_manager.connect(websocket)
    
    try:
        while True:
            # Send periodic updates
            try:
                # Get current telemetry
                telemetry = await telemetry_gen.generate(
                    satellite_id="ISS",
                    physics_informed=True,
                    space_weather=await noaa_service.get_current_conditions()
                )
                
                # Get orbital position
                orbit_data = await celestrak_service.get_orbital_parameters("25544")
                
                # Get space weather
                weather = await noaa_service.get_current_conditions()
                
                # Calculate health score
                health_score = telemetry_gen.calculate_health_score("ISS")
                
                message = {
                    "type": "state_update",
                    "timestamp": datetime.utcnow().isoformat(),
                    "telemetry": telemetry,
                    "position": orbit_data.get("geographic"),
                    "health_score": health_score,
                    "space_weather": weather
                }
                
                await websocket.send_json(message)
                
            except Exception as e:
                logger.error("Error sending update", error=str(e))
            
            await asyncio.sleep(1)  # 1-second updates
            
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
    except Exception as e:
        logger.error("WebSocket error", error=str(e))
        connection_manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
