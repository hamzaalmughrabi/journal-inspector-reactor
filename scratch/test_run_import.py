import os
from dotenv import load_dotenv
import asyncio
import httpx
import uuid

load_dotenv()

from awards_routes import _run_import, _active_imports

async def test():
    import psycopg2
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute('SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1')
    s = cur.fetchone()
    settings = {"api_key": s[0], "inst_token": s[1], "base_url": s[2], "af_id": s[3]}
    if not settings["base_url"]: settings["base_url"] = 'https://api.elsevier.com/content/search/scopus'
    
    query = f"AF-ID({settings['af_id']}) AND LOAD-DATE AFT 2025-12-01 AND LOAD-DATE BEF 2025-12-31"
    
    batch_id = str(uuid.uuid4())
    _active_imports[batch_id] = {
        "status": "running", "total": 0, "fetched": 0,
        "new": 0, "updated": 0, "skipped": 0, "errors": 0,
        "progress": 0, "log": []
    }
    
    print("Running _run_import")
    await _run_import(batch_id, 9, query, settings)
    print("Done. State:", _active_imports[batch_id])

asyncio.run(test())
