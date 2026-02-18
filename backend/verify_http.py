import asyncio
import httpx

async def verify_http():
    # URL from nasa_resp.json
    url = "https://ntrs.nasa.gov/api/citations/20250008213/downloads/lft-dsa-smallsat2025-v2.pdf"
    print(f"Fetching {url}")
    try:
        # Use a real User-Agent just in case
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        async with httpx.AsyncClient(follow_redirects=True, timeout=30.0, verify=False) as client:
            response = await client.get(url, headers=headers)
            print(f"Status: {response.status_code}")
            print(f"Content length: {len(response.content)}")
            if response.status_code == 200:
                with open("test_download.pdf", "wb") as f:
                    f.write(response.content)
                print("Saved PDF to test_download.pdf")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    asyncio.run(verify_http())
