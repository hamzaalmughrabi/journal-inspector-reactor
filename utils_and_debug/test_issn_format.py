import asyncio
import httpx
import json

async def test_issn_format():
    with open("keys.txt") as f:
        keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    api_key = keys[9]
    
    # 1898-4088
    dashed = "1898-4088"
    plain = "18984088"
    
    url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    async with httpx.AsyncClient() as client:
        # Test Dashed
        r1 = await client.get(url, headers=headers, params={"query": f"ISSN({dashed}) AND PUBYEAR IS 2024", "count": 0})
        print(f"Dashed Status: {r1.status_code}")
        try:
            count1 = r1.json().get('search-results', {}).get('opensearch:totalResults', 'MISSING_KEY')
            if count1 == 'MISSING_KEY': print(f"Dashed JSON: {r1.text}")
        except:
            print(f"Dashed Text: {r1.text}")
            count1 = "FAIL"
        
        # Test Plain
        r2 = await client.get(url, headers=headers, params={"query": f"ISSN({plain}) AND PUBYEAR IS 2024", "count": 0})
        print(f"Plain Status: {r2.status_code}")
        try:
            count2 = r2.json().get('search-results', {}).get('opensearch:totalResults', 'MISSING_KEY')
            if count2 == 'MISSING_KEY': print(f"Plain JSON: {r2.text}")
        except:
            print(f"Plain Text: {r2.text}")
            count2 = "FAIL"
        
        print(f"Dashed ({dashed}) Results: {count1}")
        print(f"Plain ({plain}) Results: {count2}")

if __name__ == "__main__":
    asyncio.run(test_issn_format())
