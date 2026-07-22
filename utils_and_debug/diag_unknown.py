import asyncio
import httpx
import json

async def diag_journal():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[0]
    
    issn = "1046-8188"
    
    # 1. Try Serial Title
    url1 = "https://api.elsevier.com/content/serial/title"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        r1 = await client.get(url1, headers=headers, params={"issn": issn, "view": "STANDARD"})
        print(f"Serial Title Status: {r1.status_code}")
        print(f"Serial Title Response: {r1.text[:500]}")
        
        # 2. Try Search API for Name
        url2 = "https://api.elsevier.com/content/search/scopus"
        r2 = await client.get(url2, headers=headers, params={"query": f"ISSN({issn})", "count": 1})
        print(f"Search API Status: {r2.status_code}")
        print(f"Search API Response: {r2.text[:500]}")

if __name__ == "__main__":
    asyncio.run(diag_journal())
