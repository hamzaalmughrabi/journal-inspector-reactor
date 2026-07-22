import os
from dotenv import load_dotenv
import asyncio
import httpx

load_dotenv()

async def test_import():
    base_url = 'https://api.elsevier.com/content/search/scopus'
    
    import psycopg2
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute('SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1')
    s = cur.fetchone()
    api_key, inst_token, base_url, af_id = s[0], s[1], s[2], s[3]
    if not base_url: base_url = 'https://api.elsevier.com/content/search/scopus'

    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    if inst_token:
        headers["X-ELS-Insttoken"] = inst_token
    
    FIELDS = (
        "dc:identifier,eid,prism:doi,dc:title,author,affiliation,"
        "prism:publicationName,prism:issn,prism:eIssn,prism:coverDate,"
        "citedby-count,load-date,source-id,openaccess,subtype,"
        "subtypeDescription,authkeywords"
    )
    query = f"AF-ID({af_id}) AND LOAD-DATE AFT 2025-12-01 AND LOAD-DATE BEF 2025-12-31"

    async with httpx.AsyncClient(timeout=30) as client:
        print(f"Requesting: {query}")
        r = await client.get(base_url, headers=headers, params={
            "query": query, "count": 25, "start": 0, "field": FIELDS, "view": "COMPLETE"
        })
        if r.status_code != 200:
            print("API ERROR:", r.text)
            return
        
        data = r.json()
        entries = data.get("search-results", {}).get("entry", [])
        if not entries:
            print("NO ENTRIES")
            return
            
        print(f"Got {len(entries)} entries. Testing parser on first entry...")
        entry = entries[0]
        # Just run the parser logic here
        from datetime import datetime
        print("Parsing keys...")
        
asyncio.run(test_import())
