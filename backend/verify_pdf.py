import asyncio
import traceback
import sys
import os

# Ensure backend is in path
sys.path.append(os.getcwd())

from services.nasa_service import nasa_service

async def verify_pdf_parsing():
    print("Starting verification with Singleton...")
    try:
        # Working URL we just verified
        pdf_url = "https://ntrs.nasa.gov/api/citations/20250008213/downloads/lft-dsa-smallsat2025-v2.pdf"
        
        print(f"Testing PDF extraction from: {pdf_url}")
        sop_text = await nasa_service.fetch_sop_from_memory(pdf_url)
        
        if sop_text and len(sop_text) > 100:
            print(f"Extracted {len(sop_text)} characters!")
            print("-" * 50)
            print(sop_text[:800] + "...")
            print("-" * 50)
        else:
            print("Extraction resulted in very little text or None.")
            if sop_text:
                print(f"Result: {sop_text}")
    except Exception as e:
        print(f"Top-level failure: {str(e)}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify_pdf_parsing())
