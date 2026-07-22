import os
import requests
import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv('DATABASE_URL')

def get_settings():
    with psycopg2.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT api_key, inst_token, base_url FROM scopus_settings LIMIT 1")
            return cur.fetchone()

settings = get_settings()
api_key, inst_token, base_url = settings[0], settings[1], settings[2]
if not base_url: base_url = "https://api.elsevier.com/content/search/scopus"

headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
if inst_token: headers["X-ELS-Insttoken"] = inst_token
params = {"query": f"EID(2-s2.0-105031486792)"}

resp = requests.get(base_url, headers=headers, params=params)
data = resp.json().get("search-results", {}).get("entry", [])[0]

# Build affiliation map
affils = data.get("affiliation", [])
if isinstance(affils, dict):
    affils = [affils]
affil_map = {}
for af in affils:
    if af.get("afid"):
        affil_map[str(af["afid"])] = af.get("affilname", "")

print("AFFIL MAP:", affil_map)

authors = data.get("author", [])
for a in authors:
    author_id = a.get("authid")
    author_affil = a.get("affilname")
    
    # Try afid mapping
    author_afids = a.get("afid", [])
    if not author_affil:
        if isinstance(author_afids, list) and len(author_afids) > 0:
            first_afid = author_afids[0].get("$", author_afids[0]) if isinstance(author_afids[0], dict) else author_afids[0]
            author_affil = affil_map.get(str(first_afid), "")
        elif isinstance(author_afids, (str, int)):
            author_affil = affil_map.get(str(author_afids), "")

    print(f"Author {author_id} -> Affil: {author_affil}")
