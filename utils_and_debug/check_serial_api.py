import asyncio
import httpx
import os

async def check_serial_api():
    keys_file = "keys.txt"
    if not os.path.exists(keys_file):
        print("keys.txt not found")
        return
        
    with open(keys_file, "r") as f:
        for line in f:
            if line.strip() and not line.strip().startswith("#"):
                api_key = line.strip()
                break
        
    issn = "10133119" # ABB Review
    url = "https://api.elsevier.com/content/serial/title"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    params = {"issn": issn, "view": "STANDARD"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params=params)
        print(f"Status Code: {r.status_code}")
        if r.status_code == 200:
            import json
            print(json.dumps(r.json(), indent=2))
        else:
            print(r.text)

if __name__ == "__main__":
    asyncio.run(check_serial_api())
