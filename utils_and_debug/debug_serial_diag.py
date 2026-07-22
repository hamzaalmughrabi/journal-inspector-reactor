import asyncio
import httpx
import json
import os

async def test_serial_batch():
    keys = open("keys.txt").readlines()
    api_key = keys[0].strip()
    
    # ISSNs that are currently "Unknown" in the report
    issns = ["1887-7052", "0003-9187", "0257-4829"]
    batch_str = ",".join(issns)
    
    url = f"https://api.elsevier.com/content/serial/title"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params={"issn": batch_str, "view": "STANDARD"})
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            entries = data.get('serial-metadata-response', {}).get('entry', [])
            print(f"Found {len(entries)} entries")
            for entry in entries:
                print(f"Title: {entry.get('dc:title')}")
                print(f"p-ISSN: {entry.get('prism:issn')}")
                print(f"e-ISSN: {entry.get('prism:eIssn')}")
                print("-" * 20)
        else:
            print(r.text)

if __name__ == "__main__":
    asyncio.run(test_serial_batch())
