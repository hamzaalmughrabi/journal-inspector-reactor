import asyncio
import httpx
import json

async def test_phase3_diag():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[1]
    
    # ISSNs known to have publications
    issns = ["0001-5210", "1784-3227"] # Acta Gastro-Enterologica Belgica
    query = " OR ".join([f"ISSN({i})" for i in issns])
    query = f"({query}) AND PUBYEAR IS 2024"
    
    url = "https://api.elsevier.com/content/search/scopus"
    params = {
        "query": query,
        "facets": "issn(count=100)",
        "count": 0
    }
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url, headers=headers, params=params)
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            facets = data.get('search-results', {}).get('facet', [])
            print(json.dumps(facets, indent=2))
        else:
            print(r.text)

if __name__ == "__main__":
    asyncio.run(test_phase3_diag())
