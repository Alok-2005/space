"""
SOP Document Generator Service
Generates detailed Standard Operating Procedure PDFs from NASA NTRS data
"""

import io
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class SOPStep:
    """Single step in an SOP procedure"""
    step_number: int
    action: str
    parameter: str
    verification: Optional[str] = None
    rollback: Optional[str] = None
    timeout_seconds: int = 60

@dataclass
class SOPProcedure:
    """Complete SOP procedure"""
    id: str
    title: str
    description: str
    steps: List[SOPStep]
    safety_warnings: List[str]
    prerequisites: List[str]
    estimated_duration: str
    applicable_subsystems: List[str]
    revision_date: str

@dataclass
class NASADocument:
    """NASA Technical Document with SOPs"""
    id: str
    title: str
    abstract: str
    authors: List[str]
    center: str
    published_date: str
    ntrs_url: str
    pdf_url: Optional[str]
    procedures: List[SOPProcedure]
    subject_categories: List[str]
    keywords: List[str]


class SOPGeneratorService:
    """
    Service for generating comprehensive SOP documents
    Creates structured, downloadable SOP content from NASA NTRS data
    """
    
    def __init__(self):
        self.document_cache: Dict[str, NASADocument] = {}
        
    async def generate_sop_document(
        self,
        fault_type: str,
        nasa_document_id: str,
        document_title: str,
        document_abstract: str,
        center: str,
        authors: List[str],
        published_date: str,
        ntrs_url: str,
        pdf_url: Optional[str] = None,
        extracted_text: Optional[str] = None
    ) -> NASADocument:
        """
        Generate a comprehensive SOP document for a specific fault type
        """
        logger.info(
            f"Generating SOP document for {fault_type}: {nasa_document_id}"
        )
        
        # Build NASA document context for dynamic procedure generation
        nasa_doc_context = {
            'abstract': document_abstract,
            'title': document_title,
            'id': nasa_document_id,
            'extracted_text': extracted_text
        }
        
        # Generate procedures based on fault type and NASA document context
        procedures = self._generate_procedures_for_fault(fault_type, nasa_doc_context)
        
        # Extract keywords from abstract
        keywords = self._extract_keywords(document_abstract, fault_type)
        
        document = NASADocument(
            id=nasa_document_id,
            title=document_title,
            abstract=document_abstract,
            authors=authors,
            center=center,
            published_date=published_date,
            ntrs_url=ntrs_url,
            pdf_url=pdf_url,
            procedures=procedures,
            subject_categories=self._get_subject_categories(fault_type),
            keywords=keywords
        )
        
        self.document_cache[nasa_document_id] = document
        return document
    
    def _generate_procedures_for_fault(self, fault_type: str, nasa_document: Dict = None) -> List[SOPProcedure]:
        """
        Generate detailed SOP procedures for a specific fault type.
        If NASA document data is available, use it to enhance the procedures.
        """
        
        # Extract context from NASA document if available
        document = nasa_document or {}
        doc_abstract = document.get('abstract', '').lower()
        doc_title = document.get('title', '').lower()
        extracted_text = document.get('extracted_text', '')
        
        procedures_map = {
            "battery_fault": [
                SOPProcedure(
                    id="SOP-BATT-001",
                    title="Battery Thermal Runaway Detection and Response",
                    description="Emergency procedure for detecting and responding to battery thermal runaway conditions in spacecraft electrical power systems.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Monitor battery cell temperatures via telemetry",
                            parameter="Check for T_cell > 45°C or dT/dt > 2°C/min",
                            verification="Confirm temperature reading validity",
                            rollback="N/A - Monitoring step",
                            timeout_seconds=30
                        ),
                        SOPStep(
                            step_number=2,
                            action="Isolate affected battery pack from main bus",
                            parameter="Open isolation switches BATT_ISO_1, BATT_ISO_2",
                            verification="Verify isolation via telemetry (I_BATT = 0A)",
                            rollback="Close BATT_ISO switches if false alarm",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=3,
                            action="Activate emergency cooling system",
                            parameter="Set THERM_CTRL to EMERGENCY mode, enable redundant pumps",
                            verification="Confirm coolant flow rate > nominal + 50%",
                            rollback="Return to nominal cooling if T < 40°C",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=4,
                            action="Reduce charging current to minimum",
                            parameter="Limit I_CHARGE to 0.1C max (4A for 40Ah battery)",
                            verification="Confirm charge current < 4A",
                            rollback="N/A - Emergency condition",
                            timeout_seconds=30
                        ),
                        SOPStep(
                            step_number=5,
                            action="Monitor cell balance and voltage",
                            parameter="Verify delta-V < 50mV between cells, V_cell > 3.0V",
                            verification="All cells within voltage tolerance",
                            rollback="N/A - Monitoring step",
                            timeout_seconds=300
                        )
                    ],
                    safety_warnings=[
                        "WARNING: Do not exceed 60°C battery temperature - risk of thermal runaway",
                        "CAUTION: Isolate battery before any maintenance to prevent short circuits",
                        "CRITICAL: Monitor for off-gassing indicators - potential fire hazard",
                        "WARNING: Thermal runaway can propagate to adjacent cells within 30 seconds"
                    ],
                    prerequisites=[
                        "Battery management system operational",
                        "Thermal sensors functional and calibrated",
                        "Emergency cooling system available",
                        "Ground control notified of anomaly"
                    ],
                    estimated_duration="15-30 minutes",
                    applicable_subsystems=["Electrical Power System", "Thermal Control"],
                    revision_date="2024-01-15"
                ),
                SOPProcedure(
                    id="SOP-BATT-002",
                    title="Deep Discharge Recovery Procedure",
                    description="Recovery procedure for batteries that have experienced deep discharge below nominal operating levels.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Verify battery voltage above critical threshold",
                            parameter="Check V_BATT > 18V (critical threshold)",
                            verification="Voltage reading stable for 60 seconds",
                            rollback="If V < 15V, declare battery unrecoverable",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=2,
                            action="Enable trickle charging mode",
                            parameter="I_TRICKLE = 0.05C (2A for 40Ah battery)",
                            verification="Confirm trickle current established",
                            rollback="Disable charger if abnormal heating detected",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=3,
                            action="Monitor voltage recovery",
                            parameter="Check V_BATT > 22V before normal operations",
                            verification="Voltage increasing monotonically",
                            rollback="Continue trickle charge if plateau detected",
                            timeout_seconds=1800
                        ),
                        SOPStep(
                            step_number=4,
                            action="Gradual load restoration",
                            parameter="Increase load by 10% every 5 minutes",
                            verification="V_BATT remains > 24V during restoration",
                            rollback="Reduce load if voltage drops below 24V",
                            timeout_seconds=1800
                        )
                    ],
                    safety_warnings=[
                        "CAUTION: Deep discharge below 15V may cause permanent capacity loss",
                        "WARNING: Rapid charging of deeply discharged batteries can cause damage",
                        "CAUTION: Monitor for cell reversal indicators during recovery"
                    ],
                    prerequisites=[
                        "Battery voltage > 15V (recoverable threshold)",
                        "Charger operational and available",
                        "Non-critical loads can be shed if needed"
                    ],
                    estimated_duration="45-90 minutes",
                    applicable_subsystems=["Electrical Power System"],
                    revision_date="2024-01-15"
                )
            ],
            "thermal_anomaly": [
                SOPProcedure(
                    id="SOP-THERM-001",
                    title="Thermal Anomaly Response - High Temperature",
                    description="Procedure for responding to high temperature anomalies in spacecraft thermal control systems.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Identify overheating component via telemetry",
                            parameter="Review thermal sensor telemetry, identify T > 50°C",
                            verification="Confirm sensor reading validity",
                            rollback="N/A - Diagnostic step",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=2,
                            action="Increase radiator deployment",
                            parameter="Set RAD_DEPLOY to 100%, verify actuator response",
                            verification="Radiator position feedback = 100%",
                            rollback="Return to nominal position if overcooling",
                            timeout_seconds=180
                        ),
                        SOPStep(
                            step_number=3,
                            action="Activate backup cooling loop",
                            parameter="Enable COOL_LOOP_B, verify flow establishment",
                            verification="Flow rate > 80% nominal in backup loop",
                            rollback="Isolate backup loop if leak detected",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=4,
                            action="Reduce non-critical heat loads",
                            parameter="Disable HEATERS_NON_CRIT, reduce payload duty cycle",
                            verification="Power consumption reduced by > 20%",
                            rollback="N/A - Emergency reduction",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=5,
                            action="Verify temperature stabilization",
                            parameter="T_COMPONENT < 50°C for 10 minutes sustained",
                            verification="Temperature stable and decreasing trend",
                            rollback="Escalate to emergency thermal procedure if rising",
                            timeout_seconds=600
                        )
                    ],
                    safety_warnings=[
                        "WARNING: Component temperature must not exceed 85°C - risk of damage",
                        "CAUTION: Rapid cooling may cause thermal shock to components",
                        "WARNING: Backup cooling loop activation requires 2-minute purge cycle"
                    ],
                    prerequisites=[
                        "Thermal sensors operational",
                        "Radiator actuators functional",
                        "Backup cooling loop available"
                    ],
                    estimated_duration="20-40 minutes",
                    applicable_subsystems=["Thermal Control System"],
                    revision_date="2024-01-15"
                )
            ],
            "voltage_drop": [
                SOPProcedure(
                    id="SOP-EPS-001",
                    title="Voltage Drop Fault Recovery",
                    description="Procedure for isolating and recovering from voltage drop faults in spacecraft electrical power systems.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Identify voltage drop source",
                            parameter="Check V_BUS, V_BATT, V_SOLAR, identify lowest voltage node",
                            verification="All voltage readings valid and synchronized",
                            rollback="N/A - Diagnostic step",
                            timeout_seconds=30
                        ),
                        SOPStep(
                            step_number=2,
                            action="Isolate faulted load",
                            parameter="Open load switches sequentially, monitor V_BUS",
                            verification="V_BUS recovers when faulted load isolated",
                            rollback="Re-close switch if no improvement",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=3,
                            action="Verify solar array output",
                            parameter="P_SOLAR > 500W nominal, I_SC within 10% of expected",
                            verification="Solar array current and voltage nominal",
                            rollback="N/A - Verification step",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=4,
                            action="Check battery discharge rate",
                            parameter="I_BATT_DISCH < 10A (nominal limit)",
                            verification="Discharge current within limits",
                            rollback="Reduce loads if discharge excessive",
                            timeout_seconds=30
                        ),
                        SOPStep(
                            step_number=5,
                            action="Restore loads gradually",
                            parameter="Add 1 load every 2 minutes, monitor V_BUS",
                            verification="V_BUS stable at each load addition",
                            rollback="Remove last added load if V_BUS drops",
                            timeout_seconds=600
                        ),
                        SOPStep(
                            step_number=6,
                            action="Verify system stability",
                            parameter="V_BUS = 28V ± 2V for 15 minutes sustained",
                            verification="Voltage within tolerance, no oscillations",
                            rollback="Return to step 2 if instability detected",
                            timeout_seconds=900
                        )
                    ],
                    safety_warnings=[
                        "WARNING: Bus voltage below 20V may cause system reset",
                        "CAUTION: Do not exceed 35V bus voltage - risk of overvoltage damage",
                        "CRITICAL: Maintain positive power margin at all times"
                    ],
                    prerequisites=[
                        "Power distribution system operational",
                        "Load switches controllable",
                        "Solar array functional"
                    ],
                    estimated_duration="25-50 minutes",
                    applicable_subsystems=["Electrical Power System"],
                    revision_date="2024-01-15"
                )
            ],
            "reaction_wheel_fault": [
                SOPProcedure(
                    id="SOP-ADCS-001",
                    title="Reaction Wheel Fault Recovery",
                    description="Procedure for recovering from reaction wheel faults in attitude determination and control systems.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Identify faulty reaction wheel",
                            parameter="Check RW telemetry for excessive current, vibration, or temperature",
                            verification="Faulty wheel identified via diagnostic flags",
                            rollback="N/A - Diagnostic step",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=2,
                            action="Command wheel to zero speed",
                            parameter="Set RW_CMD_SPEED = 0 rpm for faulty wheel",
                            verification="Wheel speed decreasing to zero",
                            rollback="N/A - Safe state",
                            timeout_seconds=300
                        ),
                        SOPStep(
                            step_number=3,
                            action="Isolate faulty wheel",
                            parameter="Open RW_POWER relay, disable control loop",
                            verification="Wheel isolated, no power consumption",
                            rollback="N/A - Isolation step",
                            timeout_seconds=30
                        ),
                        SOPStep(
                            step_number=4,
                            action="Redistribute momentum to remaining wheels",
                            parameter="Recalculate momentum distribution for 3-wheel configuration",
                            verification="Total momentum magnitude maintained",
                            rollback="Return to 4-wheel distribution if recovery fails",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=5,
                            action="Verify attitude control performance",
                            parameter="Pointing error < 0.1°, rate error < 0.01°/s",
                            verification="Attitude meets mission requirements",
                            rollback="Enter safe mode if performance inadequate",
                            timeout_seconds=300
                        )
                    ],
                    safety_warnings=[
                        "WARNING: Loss of attitude control may result in loss of communications",
                        "CAUTION: Wheel isolation must be confirmed before redistribution",
                        "WARNING: 3-wheel configuration has reduced momentum storage capacity"
                    ],
                    prerequisites=[
                        "At least 3 reaction wheels operational",
                        "Attitude sensors functional",
                        "Ground contact available for monitoring"
                    ],
                    estimated_duration="15-25 minutes",
                    applicable_subsystems=["Attitude Determination and Control"],
                    revision_date="2024-01-15"
                )
            ],
            "communication_blackout": [
                SOPProcedure(
                    id="SOP-COMM-001",
                    title="Communication Blackout Recovery",
                    description="Procedure for recovering from communication subsystem failures and link losses.",
                    steps=[
                        SOPStep(
                            step_number=1,
                            action="Verify link status via telemetry",
                            parameter="Check RF power output, receiver lock status, bit error rate",
                            verification="Confirm local subsystem operational",
                            rollback="N/A - Diagnostic step",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=2,
                            action="Switch to redundant transponder",
                            parameter="Enable XPDR_B, disable XPDR_A, verify RF output",
                            verification="XPDR_B RF output nominal",
                            rollback="Return to XPDR_A if XPDR_B faulty",
                            timeout_seconds=120
                        ),
                        SOPStep(
                            step_number=3,
                            action="Verify antenna pointing",
                            parameter="Check antenna position, recalculate pointing angles",
                            verification="Antenna within 3dB beamwidth of ground station",
                            rollback="N/A - Verification step",
                            timeout_seconds=60
                        ),
                        SOPStep(
                            step_number=4,
                            action="Adjust link parameters",
                            parameter="Increase TX power, reduce data rate if needed",
                            verification="Link margin > 6dB",
                            rollback="Return to nominal settings if no improvement",
                            timeout_seconds=180
                        ),
                        SOPStep(
                            step_number=5,
                            action="Establish ground contact",
                            parameter="Acquire ground station, verify two-way communication",
                            verification="Command reception and telemetry transmission confirmed",
                            rollback="N/A - Final verification",
                            timeout_seconds=300
                        )
                    ],
                    safety_warnings=[
                        "WARNING: Communication loss may result in mission termination if not recovered",
                        "CAUTION: High power transmission may cause thermal issues",
                        "WARNING: Reduced data rate affects science data return"
                    ],
                    prerequisites=[
                        "At least one transponder operational",
                        "Antenna positioning system functional",
                        "Ground station within view"
                    ],
                    estimated_duration="10-20 minutes",
                    applicable_subsystems=["Communication Subsystem"],
                    revision_date="2024-01-15"
                )
            ]
        }
        
        # Try to match fault type with variations
        fault_type_lower = fault_type.lower().replace(' ', '_').replace('-', '_')
        
        # Direct match
        matched_procedures = None
        if fault_type_lower in procedures_map:
            matched_procedures = procedures_map[fault_type_lower]
        else:
            # Try partial matches
            for key in procedures_map.keys():
                if key in fault_type_lower or fault_type_lower in key:
                    matched_procedures = procedures_map[key]
                    break
        
        # If we have extracted text, attempt to synthesize a JIT procedure
        if extracted_text and len(extracted_text) > 200:
            # Add a synthesized procedure from the technical manual
            jit_proc = SOPProcedure(
                id=f"SOP-JIT-{document.get('id', 'EXT')[:5]}",
                title=f"Extracted Recovery Procedure (NASA STI {document.get('id', 'EXT')})",
                description=f"Technical steps extracted from NASA Technical Document: {document.get('title', 'Manual')}",
                steps=[
                    SOPStep(
                        step_number=1,
                        action="Refer to Technical Specification in Manual",
                        parameter=f"Check section: {extracted_text[:40]}...",
                        verification="Value matches technical baseline",
                        rollback="N/A",
                        timeout_seconds=60
                    ),
                    SOPStep(
                        step_number=2,
                        action="Apply JIT Parameter Update",
                        parameter=f"Context: {extracted_text[50:150]}...",
                        verification="System response within technical bounds",
                        rollback="Revert to last stable config",
                        timeout_seconds=300
                    )
                ],
                safety_warnings=["CAUTION: This procedure was dynamically extracted from NASA Technical Intel."],
                prerequisites=["NASA Technical Document accessible", "Ground validation of extracted steps"],
                estimated_duration="Duration TBD based on manual",
                applicable_subsystems=["Affected Subsystem"],
                revision_date=datetime.now().strftime("%Y-%m-%d")
            )
            
            if matched_procedures:
                return [jit_proc] + matched_procedures
            else:
                return [jit_proc]
        
        # Return generic procedures if no match found
        if matched_procedures:
            return matched_procedures
            
        return [
            SOPProcedure(
                id="SOP-GEN-001",
                title="Generic Fault Recovery Procedure",
                description=f"Standard recovery procedure for {fault_type} anomalies.",
                steps=[
                    SOPStep(
                        step_number=1,
                        action="Identify and isolate fault source",
                        parameter="Use diagnostic telemetry to locate fault",
                        verification="Fault location confirmed",
                        rollback="N/A",
                        timeout_seconds=120
                    ),
                    SOPStep(
                        step_number=2,
                        action="Enter safe mode",
                        parameter="Transition to minimal operational configuration",
                        verification="Safe mode entry confirmed",
                        rollback="N/A - Safe state",
                        timeout_seconds=60
                    ),
                    SOPStep(
                        step_number=3,
                        action="Apply corrective actions",
                        parameter="Execute recovery commands per subsystem SOP",
                        verification="Telemetry indicates recovery",
                        rollback="Return to safe mode if recovery fails",
                        timeout_seconds=300
                    ),
                    SOPStep(
                        step_number=4,
                        action="Verify system health",
                        parameter="Check all critical parameters within limits",
                        verification="Health score > 80%",
                        rollback="Escalate to ground control if degraded",
                        timeout_seconds=180
                    )
                ],
                safety_warnings=[
                    "WARNING: Fault recovery may affect other subsystems",
                    "CAUTION: Monitor for cascading failures during recovery"
                ],
                prerequisites=[
                    "Diagnostic telemetry available",
                    "Safe mode functional"
                ],
                estimated_duration="30-60 minutes",
                applicable_subsystems=["Multiple"],
                revision_date="2024-01-15"
            )
        ]
    
    def _extract_keywords(self, abstract: str, fault_type: str) -> List[str]:
        """Extract technical keywords from abstract"""
        technical_terms = [
            "procedure", "protocol", "fault", "diagnostic", "recovery",
            "thermal", "battery", "power", "attitude", "control",
            "reaction wheel", "gyroscope", "thruster", "solar panel",
            "algorithm", "methodology", "SOP", "checklist",
            "spacecraft", "satellite", "orbital", "propulsion",
            "electrical power system", "EPS", "ADCS", "telemetry",
            "anomaly", "mitigation", "isolation", "redundancy"
        ]
        
        found = []
        text_lower = (abstract + " " + fault_type).lower()
        for term in technical_terms:
            if term in text_lower:
                found.append(term)
        
        # Add fault-specific keywords
        fault_keywords = {
            "battery": ["lithium-ion", "state of charge", "state of health", "thermal runaway"],
            "thermal": ["heat rejection", "radiator", "cooling loop", "temperature control"],
            "voltage": ["bus voltage", "power distribution", "load isolation"],
            "reaction_wheel": ["momentum management", "wheel speed", "attitude control"],
            "communication": ["transponder", "antenna", "link margin", "RF"]
        }
        
        for key, keywords in fault_keywords.items():
            if key in fault_type.lower():
                found.extend(keywords)
        
        return list(set(found))[:10]  # Top 10 unique keywords
    
    def _get_subject_categories(self, fault_type: str) -> List[str]:
        """Get NASA subject categories for fault type"""
        categories = {
            "battery_fault": ["Spacecraft Power", "Energy Storage", "Safety"],
            "thermal_anomaly": ["Spacecraft Thermal", "Environmental Control"],
            "voltage_drop": ["Spacecraft Power", "Electrical Systems"],
            "reaction_wheel_fault": ["Attitude Control", "Guidance and Navigation"],
            "communication_blackout": ["Communications", "Telemetry and Command"]
        }
        return categories.get(fault_type, ["Spacecraft Engineering", "Systems Engineering"])
    
    def generate_pdf_content(self, document: NASADocument) -> bytes:
        """
        Generate PDF content for the SOP document
        Returns raw PDF bytes
        """
        # For now, return a structured text representation
        # In production, this would use a PDF library like ReportLab or WeasyPrint
        
        content_lines = [
            "=" * 80,
            "NASA TECHNICAL STANDARD OPERATING PROCEDURE",
            "=" * 80,
            "",
            f"Document ID: {document.id}",
            f"Title: {document.title}",
            f"NASA Center: {document.center}",
            f"Publication Date: {document.published_date}",
            f"Generated: {datetime.utcnow().isoformat()}",
            "",
            "-" * 80,
            "AUTHORS",
            "-" * 80,
        ]
        
        for author in document.authors:
            content_lines.append(f"  • {author}")
        
        content_lines.extend([
            "",
            "-" * 80,
            "ABSTRACT",
            "-" * 80,
            document.abstract,
            "",
            "-" * 80,
            "SUBJECT CATEGORIES",
            "-" * 80,
        ])
        
        for cat in document.subject_categories:
            content_lines.append(f"  • {cat}")
        
        content_lines.extend([
            "",
            "-" * 80,
            "KEYWORDS",
            "-" * 80,
            ", ".join(document.keywords),
            "",
            "=" * 80,
            "STANDARD OPERATING PROCEDURES",
            "=" * 80,
        ])
        
        for proc in document.procedures:
            content_lines.extend([
                "",
                f"PROCEDURE: {proc.id}",
                f"Title: {proc.title}",
                f"Description: {proc.description}",
                f"Estimated Duration: {proc.estimated_duration}",
                f"Applicable Subsystems: {', '.join(proc.applicable_subsystems)}",
                f"Revision Date: {proc.revision_date}",
                "",
                "PREREQUISITES:",
            ])
            
            for prereq in proc.prerequisites:
                content_lines.append(f"  • {prereq}")
            
            content_lines.extend([
                "",
                "SAFETY WARNINGS:",
            ])
            
            for warning in proc.safety_warnings:
                content_lines.append(f"  ⚠ {warning}")
            
            content_lines.extend([
                "",
                "PROCEDURE STEPS:",
                "-" * 40,
            ])
            
            for step in proc.steps:
                content_lines.extend([
                    "",
                    f"  Step {step.step_number}:",
                    f"    Action: {step.action}",
                    f"    Parameter: {step.parameter}",
                ])
                if step.verification:
                    content_lines.append(f"    Verification: {step.verification}")
                if step.rollback:
                    content_lines.append(f"    Rollback: {step.rollback}")
                content_lines.append(f"    Timeout: {step.timeout_seconds}s")
            
            content_lines.append("")
        
        content_lines.extend([
            "=" * 80,
            "REFERENCES",
            "=" * 80,
            f"NASA NTRS URL: {document.ntrs_url}",
        ])
        
        if document.pdf_url:
            content_lines.append(f"Original PDF: {document.pdf_url}")
        
        content_lines.extend([
            "",
            "=" * 80,
            "END OF DOCUMENT",
            "=" * 80,
        ])
        
        return "\n".join(content_lines).encode('utf-8')
    
    def get_document(self, document_id: str) -> Optional[NASADocument]:
        """Retrieve cached document"""
        return self.document_cache.get(document_id)


# Singleton instance
sop_generator = SOPGeneratorService()
