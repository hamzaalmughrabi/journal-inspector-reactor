import requests
import json
import os
import time
import sqlite3
from datetime import datetime

AF_ID = "60042753"
DB_PATH = "scopus_cache.db"

def load_keys():
    keys = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for line in f:
                k = line.strip()
                if k and not k.startswith("#"):
                    keys.append(k)
    return keys

KEYS = load_keys()
CURRENT_KEY_INDEX = 0

def get_next_key():
    global CURRENT_KEY_INDEX
    key = KEYS[CURRENT_KEY_INDEX]
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(KEYS)
    return key

def fetch_scopus_count(query, use_primary=False):
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if (use_primary and KEYS) else get_next_key()
    headers = {
        "X-ELS-APIKey": api_key,
        "httpAccept": "application/json"
    }
    params = {
        "query": query,
        "count": 0
    }
    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        if response.status_code == 200:
            return int(response.json().get('search-results', {}).get('opensearch:totalResults', 0))
        else:
            print(f"  Warning: Count failed for {query} ({response.status_code})")
            return 0
    except:
        return 0

def fetch_yearly_trend():
    current_year = datetime.now().year
    trend = {}
    for year in range(current_year, current_year - 11, -1):
        count = fetch_scopus_count(f"AF-ID({AF_ID}) AND PUBYEAR IS {year}", use_primary=True)
        trend[year] = count
        print(f"    Year {year}: {count}")
    return trend

def fetch_subject_areas():
    print("  Calculating subject areas via search...")
    subjects = [
        {"label": "Computer Science", "code": "COMP"},
        {"label": "Engineering", "code": "ENGI"},
        {"label": "Medicine", "code": "MEDI"},
        {"label": "Social Sciences", "code": "SOCI"},
        {"label": "Physics/Astronomy", "code": "PHYS"},
        {"label": "Mathematics", "code": "MATH"},
        {"label": "Business/Mgmt", "code": "BUSI"},
        {"label": "Environmental Science", "code": "ENVI"},
        {"label": "Energy", "code": "ENER"},
        {"label": "Materials Science", "code": "MATE"}
    ]
    
    results = []
    for sub in subjects:
        count = fetch_scopus_count(f"AF-ID({AF_ID}) AND SUBJAREA({sub['code']})", use_primary=True)
        if count > 0:
            results.append({"label": sub['label'], "count": count})
            print(f"    {sub['label']}: {count}")
    
    results.sort(key=lambda x: x['count'], reverse=True)
    return results[:5]


def fetch_all_citations_and_h_index():
    url = "https://api.elsevier.com/content/search/scopus"
    all_citations = []
    start = 0
    count = 25
    
    total_docs = fetch_scopus_count(f"AF-ID({AF_ID})", use_primary=True)
    print(f"Total documents to process for citations: {total_docs}")
    
    params = {
        "query": f"AF-ID({AF_ID})",
        "count": count,
        "sort": "-citedby-count",
        "field": "citedby-count"
    }
    
    while start < total_docs and start < 5000:
        api_key = get_next_key()
        headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
        params["start"] = start
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            if response.status_code == 200:
                entries = response.json().get('search-results', {}).get('entry', [])
                if not entries: break
                for entry in entries: all_citations.append(int(entry.get('citedby-count', 0)))
                start += count
            elif response.status_code == 429:
                time.sleep(1)
            else: break
        except: break
            
    total_citations = sum(all_citations)
    h_index = 0
    for i, citations in enumerate(all_citations):
        if citations >= i + 1: h_index = i + 1
        else: break
            
    return total_citations, h_index

def save_to_db(metrics_dict):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS zu_metrics (key TEXT PRIMARY KEY, value TEXT)")
        for k, v in metrics_dict.items():
            conn.execute("INSERT OR REPLACE INTO zu_metrics (key, value) VALUES (?, ?)", (k, str(v)))
        conn.commit()

def update_zu_metrics():
    print(f"Fetching Enhanced ZU Metrics for AF-ID {AF_ID}...")
    
    # Core Counts (Fast)
    total_papers = fetch_scopus_count(f"AF-ID({AF_ID})", use_primary=True)
    conference_papers = fetch_scopus_count(f"AF-ID({AF_ID}) AND (DOCTYPE(cp) OR SRCTYPE(p))", use_primary=True)
    books_chapters = fetch_scopus_count(f"AF-ID({AF_ID}) AND (DOCTYPE(bk) OR DOCTYPE(ch))", use_primary=True)
    supported_by_zu = fetch_scopus_count(f"AF-ID({AF_ID}) AND FUND-SPONSOR(Zarqa)", use_primary=True)
    
    print("  Fetching yearly trend...")
    yearly_trend = fetch_yearly_trend()
    
    print("  Fetching subject areas...")
    subject_areas = fetch_subject_areas()
    
    
    # Save Fast Metrics Immediately
    fast_metrics = {
        "timestamp": datetime.now().isoformat(),
        "total_papers": total_papers,
        "conference_papers": conference_papers,
        "books_chapters": books_chapters,
        "supported_by_zu": supported_by_zu,
        "yearly_trend": json.dumps(yearly_trend),
        "subject_areas": json.dumps(subject_areas)
    }
    print("Saving intermediate metrics to database...")
    save_to_db(fast_metrics)
    
    print("  Fetching citations and h-index (batch process - slow)...")
    total_citations, h_index = fetch_all_citations_and_h_index()
    
    slow_metrics = {
        "total_citations": total_citations,
        "h_index": h_index,
        "timestamp": datetime.now().isoformat()
    }
    
    print("Saving final citation metrics to database...")
    save_to_db(slow_metrics)
    
    
    print("ZU Metrics Update Complete.")
    return fast_metrics

if __name__ == "__main__":
    update_zu_metrics()
