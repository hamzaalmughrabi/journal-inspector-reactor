import asyncio
import httpx
import json

async def test_enhanced_batch():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[0]
    
    # Well known journals
    issns = ["2374-7943", "1784-3227"] 
    batch_str = ",".join(issns)
    
    url = f"https://api.elsevier.com/content/serial/title"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params={"issn": batch_str, "view": "ENHANCED"})
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            entries = data.get('serial-metadata-response', {}).get('entry', [])
            for entry in entries:
                print(f"Title: {entry.get('dc:title')}")
                counts = entry.get('yearly-data', {}).get('info', [])
                print(f"Counts: {counts}")
                print("-" * 20)
        else:
            print(r.text)

if __name__ == "__main__":
    asyncio.run(test_enhanced_batch())
