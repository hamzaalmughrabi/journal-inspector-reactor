import asyncio
import httpx
import json

async def test_all_years():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[9]
    
    issn = "1046-8188"
    url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        for year in [2024]:
            # Dashed
            r1 = await client.get(url, headers=headers, params={"query": f"ISSN(1046-8188) AND PUBYEAR IS {year}", "count": 0})
            c1 = r1.json().get('search-results', {}).get('opensearch:totalResults', '0')
            
            # Plain
            r2 = await client.get(url, headers=headers, params={"query": f"ISSN(10468188) AND PUBYEAR IS {year}", "count": 0})
            c2 = r2.json().get('search-results', {}).get('opensearch:totalResults', '0')
            
            print(f"Year {year} Dashed: {c1}")
            print(f"Year {year} Plain: {c2}")

if __name__ == "__main__":
    asyncio.run(test_all_years())
