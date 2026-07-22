import os
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import time

load_dotenv()
DB_URL = os.getenv('DATABASE_URL')

def db_execute(query, params=None):
    with psycopg2.connect(DB_URL) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            if query.strip().upper().startswith("SELECT"):
                return cur.fetchall()
            conn.commit()

def backfill():
    settings = db_execute("SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1")
    if not settings:
        print("No Scopus API key found.")
        return
    api_key = settings[0]["api_key"]
    inst_token = settings[0].get("inst_token")
    base_url = settings[0].get("base_url", "https://api.elsevier.com/content/search/scopus")
    zarqa_afid = str(settings[0].get("af_id", "60042753"))

    papers = db_execute("""
        SELECT p.id, p.eid 
        FROM research_papers p
        WHERE EXISTS (
            SELECT 1 FROM paper_authors a 
            WHERE a.paper_id = p.id AND a.affiliation IS NULL
        )
    """)

    if not papers:
        print("No authors found with missing affiliations.")
        return

    print(f"Found {len(papers)} papers with authors missing affiliations.")

    for i, p in enumerate(papers):
        try:
            url = base_url
            headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
            if inst_token:
                headers["X-ELS-Insttoken"] = inst_token
            params = {
                "query": f"EID({p['eid']})",
                "field": "author,affiliation"
            }
            resp = requests.get(url, headers=headers, params=params, timeout=15.0)
            if resp.status_code != 200:
                print(f"Failed to fetch {p['eid']}: {resp.status_code}")
                time.sleep(1)
                continue
            
            data = resp.json().get("search-results", {})
            entries = data.get("entry", [])
            if not entries:
                continue
            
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
            
            updated_any = False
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
                        
                if author_affil:
                    db_execute("""
                        UPDATE paper_authors 
                        SET affiliation = %s 
                        WHERE paper_id = %s AND scopus_author_id = %s
                    """, (author_affil, p['id'], str(author_id)))
                    updated_any = True
                    
            if updated_any:
                print(f"[{i+1}/{len(papers)}] Updated EID {p['eid']}")
            time.sleep(0.5)
        except Exception as e:
            print(f"Error {p['eid']}: {e}")

if __name__ == "__main__":
    backfill()
