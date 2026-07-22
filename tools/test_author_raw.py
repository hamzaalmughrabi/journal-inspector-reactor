import asyncio
import httpx
import json

async def test():
    with open("keys.txt") as f:
        api_keys = f.read().splitlines()
        
    try:
        with open("inst_token.txt") as f:
            inst_token = f.read().strip()
    except:
        inst_token = ""
    
    author_id = "5719784239" # Try the length-10 ID first
    url = f"https://api.elsevier.com/content/author/author_id/{author_id}"
    
    async with httpx.AsyncClient() as client:
        for api_key in api_keys:
            if not api_key.strip(): continue
            headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
            if inst_token:
                headers["X-ELS-Insttoken"] = inst_token
            resp = await client.get(url, headers=headers)

            if resp.status_code == 200:
                print(f"Success with key starting with {api_key[:5]}")
                break
        
        
        if resp.status_code != 200:
            print("All keys failed")
            return
            
        print(f"Fetching {url}")
        if resp.status_code == 200:
            data = resp.json()
            prof = data.get('author-retrieval-response', [{}])[0].get('author-profile', {})
            aff_history = prof.get('affiliation-history', {})
            aff_current = prof.get('affiliation-current', {})
            print("Current Affiliation:")
            print(json.dumps(aff_current, indent=2))
            print("\nAffiliation History:")
            print(json.dumps(aff_history, indent=2))
        else:
            print(f"Error: {resp.status_code}")
            print(resp.text)

if __name__ == "__main__":
    asyncio.run(test())
