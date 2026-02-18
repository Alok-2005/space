import httpx
import asyncio
import io
from typing import List, Dict, Optional
from pydantic import BaseModel

class NASACitation(BaseModel):
    id: str
    title: str
    description: Optional[str]
    pdf_url: Optional[str]
    score: float
    published_date: Optional[str] = None
    organization: Optional[str] = "NASA"
    subject_categories: List[str] = []

from src.services.dynamic_config import config_service

class NASANTRSService:
    """
    Discovery Layer: Interface for NASA NTRS API
    Zero-Storage RAG: Fetches and parses manuals directly in memory
    """
    
    def __init__(self):
        self.config = config_service.get_config('nasa_ntrs')
        self.search_url = self.config.get('base_url', "https://ntrs.nasa.gov/api/citations") + self.config.get('search_endpoint', "/search")
    
    @property
    def fault_map(self):
        """Get fault map from dynamic config with local fallbacks"""
        ntrs_config = config_service.get_config('nasa_ntrs')
        return ntrs_config.get('query_templates', {
            "voltage_drop": "battery power system voltage",
            "thermal_anomaly": "thermal management heat overtemperature",
            "battery_fault": "lithium ion battery failure",
            "reaction_wheel_fault": "attitude control reaction wheel",
            "radiation_seu": "single event upset radiation",
            "communication_blackout": "satellite communication link loss"
        })

    async def search_manuals(self, fault_type: str, limit: int = 3) -> List[NASACitation]:
        """
        Search for relevant NASA technical manuals based on fault type
        Uses a tiered search strategy:
        1. Specific mapped search term
        2. Broad subsystem search
        3. Generic satellite fault search
        """
        # Tier 1: Try specific mapping
        search_term = self.fault_map.get(fault_type.lower(), fault_type.replace('_', ' '))
        queries = [
            f"satellite {search_term}",
            f"spacecraft {fault_type.replace('_', ' ')} recovery",
            f"NASA technical standard {fault_type.split('_')[0]}",
            "satellite anomaly recovery procedure"
        ]
        
        headers = {"Accept": "application/json"}
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            for query in queries:
                try:
                    params = {"q": query, "size": limit}
                    print(f"🔍 JIT Discovery: Querying NASA NTRS for '{query}'...")
                    response = await client.get(self.search_url, params=params, headers=headers)
                    response.raise_for_status()
                    data = response.json()
                    
                    if not data.get("results"):
                        print(f"ℹ️ No results for '{query}', trying fallback...")
                        continue

                    results = []
                    for item in data.get("results", []):
                        pdf_url = None
                        downloads = item.get("downloads", [])
                        if downloads:
                            for dl in downloads:
                                links = dl.get("links", {})
                                pdf_path = links.get("pdf")
                                if pdf_path:
                                    pdf_url = f"https://ntrs.nasa.gov{pdf_path}" if pdf_path.startswith("/") else pdf_path
                                    break
                        
                        results.append(NASACitation(
                            id=str(item.get("id")),
                            title=item.get("title", "Untitled Technical Manual"),
                            description=str(item.get("abstract") or item.get("description", ""))[:1500] + "...",
                            pdf_url=pdf_url,
                            score=float(item.get("_meta", {}).get("score", 0.0)),
                            published_date=item.get("publications", [{}])[0].get("publicationDate") if item.get("publications") else None,
                            organization=item.get("authorAffiliations", [{}])[0].get("organization") if item.get("authorAffiliations") else "NASA",
                            subject_categories=item.get("subjectCategories", [])
                        ))
                    
                    if results:
                        print(f"Found {len(results)} relevant NASA documents for '{query}'")
                        return results
                        
                except Exception as e:
                    print(f"NASA NTRS API Error for query '{query}': {e}")
                    continue
                    
            return []

    async def fetch_sop_from_memory(self, pdf_url: str) -> str:
        """
        Parsing Layer (Zero-Storage RAG): 
        Pulls PDF from URL into memory and extracts SOP blocks
        """
        if not pdf_url:
            return "No direct manual URL available for this citation."
            
        async with httpx.AsyncClient(follow_redirects=True, timeout=20.0) as client:
            try:
                print(f"Memory Fetch: Reading remote PDF from {pdf_url}...")
                response = await client.get(pdf_url)
                response.raise_for_status()
                pdf_content = response.content
                
                # Parse PDF in-memory using pypdf
                try:
                    import pypdf
                    reader = pypdf.PdfReader(io.BytesIO(pdf_content))
                    
                    # Extract text from first 10 pages (broadened to find procedures)
                    full_text = ""
                    max_pages = min(15, len(reader.pages))
                    print(f"PDF Reader: Total pages: {len(reader.pages)}, Reading: {max_pages}")
                    for i in range(max_pages):
                        page_text = reader.pages[i].extract_text()
                        if page_text:
                            full_text += page_text + "\n"
                    
                    print(f"Total extracted text length: {len(full_text)} characters")
                    
                    # Enhanced extraction logic for SOPs
                    sop_markers = [
                        "PROCEDURE", "SOP", "CORRECTIVE ACTION", "RECOVERY", 
                        "EMERGENCY", "CONTINGENCY", "WARNING", "CAUTION",
                        "FAULT ISOLATION", "TROUBLESHOOTING"
                    ]
                    
                    best_block = ""
                    max_marker_density = 0
                    
                    # Split into paragraphs and scoring
                    paragraphs = full_text.split('\n\n')
                    for i in range(len(paragraphs)):
                        # Look at a window of paragraphs
                        window = "\n\n".join(paragraphs[i:i+3])
                        score = sum(1 for m in sop_markers if m in window.upper())
                        
                        if score > max_marker_density:
                            max_marker_density = score
                            best_block = window
                    
                    if best_block and max_marker_density >= 1:
                        return f"[Extracted from NASA {pdf_url.split('/')[-1]}]\n\n{best_block}"
                            
                    # Fallback to first 2000 chars if no dense markers found
                    return full_text[:2000] + "..."
                    
                except ImportError:
                    return f"PyPDF not installed. Raw metadata available at {pdf_url}"
                    
            except Exception as e:
                print(f"Memory Reading Error: {e}")
                return f"Failed to read manual at source. Error: {str(e)}"

# Singleton for easy access
nasa_service = NASANTRSService()
