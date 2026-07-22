import asyncio, httpx, app
async def test():
    issn = '2367-3613'
    url = 'https://api.elsevier.com/content/search/scopus'
    params = {'query': f'ISSN("{issn}")', 'count': 10}
    
    api_key = app.akm.keys[0] # Let's try the first key
    
    print("Testing WITHOUT Insttoken...")
    headers1 = {'X-ELS-APIKey': api_key, 'httpAccept': 'application/json'}
    async with httpx.AsyncClient() as client:
        r1 = await client.get(url, headers=headers1, params=params, timeout=15)
        print('Status:', r1.status_code)
        print('Body:', r1.text[:200])
        
    if app.akm.inst_token:
        print("\nTesting WITH Insttoken...")
        headers2 = {'X-ELS-APIKey': api_key, 'httpAccept': 'application/json', 'X-ELS-Insttoken': app.akm.inst_token}
        async with httpx.AsyncClient() as client:
            r2 = await client.get(url, headers=headers2, params=params, timeout=15)
            print('Status:', r2.status_code)
            print('Body:', r2.text[:200])

asyncio.run(test())
