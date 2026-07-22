import os
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv('DATABASE_URL')

def db_execute(query, params=None):
    with psycopg2.connect(DB_URL) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            if query.strip().upper().startswith("SELECT"):
                return cur.fetchall()
            conn.commit()

settings = db_execute("SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1")
api_key = settings[0]["api_key"]
inst_token = settings[0].get("inst_token")
base_url = settings[0].get("base_url", "https://api.elsevier.com/content/search/scopus")
zarqa_afid = str(settings[0].get("af_id", "60042753"))

# Get one paper
p = db_execute("SELECT id, eid FROM research_papers WHERE eid = '2-s2.0-105031486792' LIMIT 1")[0]

headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
if inst_token:
    headers["X-ELS-Insttoken"] = inst_token
params = {
    "query": f"EID({p['eid']})",
    "field": "author,affiliation"
}
resp = requests.get(base_url, headers=headers, params=params, timeout=15.0)
data = resp.json().get("search-results", {})
entries = data.get("entry", [])
entry = entries[0]

affils = entry.get("affiliation", [])
if isinstance(affils, dict):
    affils = [affils]
affil_map = {}
for af in affils:
    if af.get("afid"):
        affil_map[str(af["afid"])] = af.get("affilname", "")

authors = entry.get("author", [])
if isinstance(authors, dict):
    authors = [authors]

for a in authors:
    author_id = a.get("authid")
    if not author_id: continue
    
    author_affil = a.get("affilname")
    
    author_afids = a.get("afid", [])
    if isinstance(author_afids, dict):
        author_afids = [author_afids]
        
    afid_list = []
    for af in author_afids:
        if isinstance(af, dict):
            afid_list.append(str(af.get("$", "")))
        else:
            afid_list.append(str(af))
            
    if zarqa_afid in afid_list:
        author_affil = "Zarqa University"
    elif not author_affil:
        for afid in afid_list:
            if afid in affil_map:
                author_affil = affil_map[afid]
                break
        if not author_affil:
            author_affil = "External Affiliation"
            
    print(f"Scopus ID {author_id} -> Affiliation: {author_affil}")
    
    # Check if it exists in db
    db_author = db_execute("SELECT * FROM paper_authors WHERE paper_id = %s AND scopus_author_id = %s", (p['id'], str(author_id)))
    if db_author:
        print(f"  Found in DB: {db_author[0]}")
    else:
        print(f"  NOT FOUND IN DB! (paper_id={p['id']}, scopus_author_id={author_id})")
        # Check if it matches without string cast?
        all_authors = db_execute("SELECT * FROM paper_authors WHERE paper_id = %s", (p['id'],))
        for x in all_authors:
            print(f"    Available in DB: {x['scopus_author_id']} (type: {type(x['scopus_author_id'])})")
