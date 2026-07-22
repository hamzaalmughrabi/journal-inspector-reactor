import asyncio
import httpx
import os

async def check_issn(issn):
    api_key = None
    with open("keys.txt", "r") as f:
        for line in f:
            if line.strip() and not line.strip().startswith("#"):
                api_key = line.strip()
                break
    
    url = "https://api.elsevier.com/content/serial/title"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    params = {"issn": issn, "view": "STANDARD"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params=params)
        if r.status_code == 200:
            import json
            print(json.dumps(r.json(), indent=2))
        else:
            print(f"Error: {r.status_code} - {r.text}")

if __name__ == "__main__":
    asyncio.run(check_issn("2146-4405"))
