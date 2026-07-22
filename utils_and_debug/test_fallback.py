import asyncio
import httpx
import json

async def test_fallback():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[5] # Use a fresh key
    
    issn = "1046-8188"
    url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params={"query": f"ISSN({issn})", "count": 1})
        if r.status_code == 200:
            data = r.json()
            entry = data.get('search-results', {}).get('entry', [{}])[0]
            title = entry.get('prism:publicationName', 'STILL_UNKNOWN')
            print(f"Found Title via Search: {title}")
        else:
            print(f"Error: {r.status_code} - {r.text}")

if __name__ == "__main__":
    asyncio.run(test_fallback())
