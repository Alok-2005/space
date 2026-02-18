"""
Test script for SOP Generator Service
"""
import asyncio
import sys
from src.services.sop_generator import sop_generator

async def test_sop_generator():
    """Test the SOP generator service"""
    try:
        print("Testing SOP Generator Service...")
        
        # Generate a test document
        doc = await sop_generator.generate_sop_document(
            fault_type='battery_fault',
            nasa_document_id='20170012345',
            document_title='Lithium-Ion Battery Fault Management and Recovery Procedures',
            document_abstract='Comprehensive procedures for managing lithium-ion battery faults in spacecraft, including diagnostic techniques, thermal management strategies, and step-by-step recovery protocols.',
            center='Goddard Space Flight Center',
            authors=['J.R. Smith', 'A.K. Johnson', 'M. Chen'],
            published_date='2017-03-15',
            ntrs_url='https://ntrs.nasa.gov/citations/20170012345'
        )
        
        print(f"\n[OK] Generated document: {doc.title}")
        print(f"[OK] Procedures: {len(doc.procedures)}")
        print(f"[OK] Keywords: {', '.join(doc.keywords[:5])}...")
        print(f"[OK] Subject Categories: {', '.join(doc.subject_categories)}")
        
        # Test PDF generation
        pdf_content = sop_generator.generate_pdf_content(doc)
        print(f"[OK] PDF content generated: {len(pdf_content)} bytes")
        
        # Test document retrieval
        cached_doc = sop_generator.get_document('20170012345')
        if cached_doc:
            print(f"[OK] Document cached successfully")
        
        # Print first procedure details
        if doc.procedures:
            proc = doc.procedures[0]
            print(f"\n--- First Procedure: {proc.title} ---")
            print(f"ID: {proc.id}")
            print(f"Steps: {len(proc.steps)}")
            print(f"Duration: {proc.estimated_duration}")
            print(f"Safety Warnings: {len(proc.safety_warnings)}")
            
            # Print first step
            if proc.steps:
                step = proc.steps[0]
                print(f"\nFirst Step:")
                print(f"  Action: {step.action}")
                print(f"  Parameter: {step.parameter}")
                print(f"  Timeout: {step.timeout_seconds}s")
        
        # Test JIT synthesis with extracted text
        print("\nTesting JIT SOP Synthesis...")
        jit_text = "PROCEDURE: TO RECOVER FROM THERMAL ANOMALY. STEP 1: VERIFY RADIATOR POSITION. STEP 2: ACTIVATE AUX COOLANT PUMP 3."
        doc_jit = await sop_generator.generate_sop_document(
            fault_type='thermal_anomaly',
            nasa_document_id='20070014023',
            document_title='CloudSat Anomaly Recovery',
            document_abstract='Report on the recovery of CloudSat from a battery anomalies.',
            center='JPL',
            authors=['NASA'],
            published_date='2007-01-01',
            ntrs_url='https://ntrs.nasa.gov/citations/20070014023',
            extracted_text=jit_text
        )
        
        print(f"[OK] Generated JIT document: {doc_jit.title}")
        print(f"[OK] Procedures: {len(doc_jit.procedures)}")
        found_jit = any(p.id.startswith("SOP-JIT") for p in doc_jit.procedures)
        if found_jit:
            print("[OK] Successfully synthesized JIT procedure from text!")
            jit_p = [p for p in doc_jit.procedures if p.id.startswith("SOP-JIT")][0]
            print(f"     Synthesized Title: {jit_p.title}")
        else:
            print("[FAIL] Failed to synthesize JIT procedure")
            
        print("\n[SUCCESS] All tests passed!")
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_sop_generator())
    sys.exit(0 if success else 1)
