import requests
import json
import sqlite3
from datetime import datetime

AF_ID = "60042753"
DB_PATH = "scopus_cache.db"
API_KEY = "3cb890257778b6680a6b16e47f202353" # Using the primary key

def fetch_scopus_count(query):
    url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": API_KEY, "httpAccept": "application/json"}
    params = {"query": query, "count": 0}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        if response.status_code == 200:
            return int(response.json().get('search-results', {}).get('opensearch:totalResults', 0))
    except: pass
    return 0

def fetch_subject_areas():
    print("Testing Subject Area Fetching...")
    subjects = [
        {"label": "Computer Science", "code": "COMP"},
        {"label": "Engineering", "code": "ENGI"},
        {"label": "Medicine", "code": "MEDI"}
    ]
    results = []
    for sub in subjects:
        count = fetch_scopus_count(f"AF-ID({AF_ID}) AND SUBJAREA({sub['code']})")
        if count > 0:
            results.append({"label": sub['label'], "count": count})
            print(f"  {sub['label']}: {count}")
    results.sort(key=lambda x: x['count'], reverse=True)
    return results

def debug_save():
    data = fetch_subject_areas()
    val = json.dumps(data)
    print(f"JSON string to save: {val}")
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT OR REPLACE INTO zu_metrics (key, value) VALUES ('subject_areas', ?)", (val,))
        conn.commit()
    
    # Verify immediately
    cursor = conn.execute("SELECT value FROM zu_metrics WHERE key = 'subject_areas'")
    print(f"VERIFIED FROM DB: {cursor.fetchone()[0]}")

if __name__ == "__main__":
    debug_save()
