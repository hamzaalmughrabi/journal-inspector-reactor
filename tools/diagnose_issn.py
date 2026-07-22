import asyncio
import httpx
import os

async def check_issn(issn):
    # Try to find a key
    if os.path.exists("keys.txt"):
        with open("keys.txt", 'r') as f:
            keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    else:
        print("No keys found")
        return

    key = keys[0]
    headers = {"X-ELS-APIKey": key, "httpAccept": "application/json"}
    url = "https://api.elsevier.com/content/serial/title"
    params = {"issn": issn, "view": "STANDARD"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params=params)
        if r.status_code == 200:
            data = r.json()
            entry = data.get('serial-metadata-response', {}).get('entry', [])[0]
            print(f"ISSN: {issn}")
            print(f"Title: {entry.get('dc:title')}")
            print(f"Aggregation Type: {entry.get('prism:aggregationType')}")
            print(f"Status: {entry.get('source-status')}")
            print(f"Coverage: {entry.get('coverageStartYear')} - {entry.get('coverageEndYear')}")
        else:
            print(f"Error: {r.status_code} {r.text}")

if __name__ == '__main__':
    asyncio.run(check_issn("2051-2317"))
