import asyncio
import httpx
import json

async def test():
    with open("keys.txt") as f:
        api_keys = f.read().splitlines()
        
    author_id = "57203092682"
    url = "https://api.elsevier.com/content/search/author"
    
    async with httpx.AsyncClient() as client:
        for api_key in api_keys:
            if not api_key.strip(): continue
            headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
            params = {"query": f"AU-ID({author_id})"}
            resp = await client.get(url, headers=headers, params=params)
            if resp.status_code == 200:
                data = resp.json()
                print(json.dumps(data, indent=2))
                break
            else:
                print(f"Key {api_key[:5]} failed: {resp.status_code} - {resp.text}")
        
        if resp.status_code != 200:
            print("All keys failed")

if __name__ == "__main__":
    asyncio.run(test())
