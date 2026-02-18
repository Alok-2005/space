import asyncio
from services.nasa_service import NASANTRSService

async def verify_nasa_discovery():
    service = NASANTRSService()
    query = "thermal_anomaly"
    print(f"Verifying NASA NTRS Discovery with query (mapped): {query}")
    results = await service.search_manuals(query)
    
    if results:
        print(f"Found {len(results)} manuals!")
        for i, res in enumerate(results):
            print(f"   [{i}] {res.title} (ID: {res.id})")
            if res.pdf_url:
                print(f"       URL: {res.pdf_url}")
    else:
        print("❌ No manuals found. Try a broader search.")

if __name__ == "__main__":
    asyncio.run(verify_nasa_discovery())
