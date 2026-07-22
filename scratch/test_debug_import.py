import os, asyncio, httpx, uuid
from dotenv import load_dotenv
load_dotenv()
from awards_routes import db_execute, db_run

async def test_run():
    import psycopg2
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute('SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1')
    s = cur.fetchone()
    settings = {"api_key": s[0], "inst_token": s[1], "base_url": s[2], "af_id": s[3]}
    if not settings["base_url"]: settings["base_url"] = 'https://api.elsevier.com/content/search/scopus'
    
    query = f"AF-ID({settings['af_id']}) AND LOAD-DATE AFT 2025-12-01 AND LOAD-DATE BEF 2025-12-31"
    batch_id = str(uuid.uuid4())
    state = {
        "status": "running", "total": 0, "fetched": 0,
        "new": 0, "updated": 0, "skipped": 0, "errors": 0,
        "progress": 0, "log": []
    }
    cycle_id = 9
    
    start = 0
    total = None
    base_url = settings["base_url"]
    headers = {"X-ELS-APIKey": settings["api_key"], "httpAccept": "application/json"}
    if settings.get("inst_token"):
        headers["X-ELS-Insttoken"] = settings["inst_token"]
    FIELDS = "dc:identifier,eid"
    
    try:
        print("Starting httpx client...")
        async with httpx.AsyncClient(timeout=30) as client:
            print("Client started.")
            print("Requesting:", base_url, query)
            r = await client.get(base_url, headers=headers, params={
                "query": query, "count": 25, "start": start,
                "field": FIELDS, "view": "COMPLETE"
            })
            print("Response:", r.status_code)
            if r.status_code != 200:
                print("Error:", r.text)
                return
            data = r.json().get("search-results", {})
            total = int(data.get("opensearch:totalResults", 0))
            entries = data.get("entry", [])
            print(f"Total: {total}, Entries: {len(entries)}")
            
            print("Updating DB...")
            await asyncio.to_thread(db_run, f"UPDATE import_batches SET total_fetched={start} WHERE id='{batch_id}'")
            print("DB Update finished")
    except Exception as e:
        print(f"Exception: {e}")

asyncio.run(test_run())
