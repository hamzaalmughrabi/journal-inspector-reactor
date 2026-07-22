import requests
import json
import os

def load_keys():
    k = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for l in f:
                l = l.strip()
                if l and not l.startswith("#"): k.append(l)
    return k

keys = load_keys()
api_key = keys[0]
headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}

# 1. Check Discontinued Journal (A. M. A. archives of pathology)
issn_disc = "0096-6711"
url_disc = f"https://api.elsevier.com/content/serial/title/issn/{issn_disc}"
print(f"--- Checking Discontinued: {issn_disc} ---")
r1 = requests.get(url_disc, headers=headers, params={"view": "STANDARD"})
if r1.status_code == 200:
    entry = r1.json()['serial-metadata-response']['entry'][0]
    print(f"coverage-end-year: {entry.get('coverage-end-year')}")
    print(f"source-status: {entry.get('source-status')}")
    print(f"history: {entry.get('history')}")
    # print(json.dumps(entry, indent=2))
else:
    print(f"Error {r1.status_code}")

# 2. Check Active Journal (3 Biotech)
issn_active = "2190-572X"
url_active = f"https://api.elsevier.com/content/serial/title/issn/{issn_active}"
print(f"\n--- Checking Active: {issn_active} ---")
r2 = requests.get(url_active, headers=headers, params={"view": "STANDARD"})
if r2.status_code == 200:
    entry = r2.json()['serial-metadata-response']['entry'][0]
    sid = entry.get('source-id')
    title = entry.get('dc:title')
    print(f"Source ID: {sid}, Title: {title}")
    
    # Try search query
    s_url = "https://api.elsevier.com/content/search/scopus"
    q = f'SOURCE-ID({sid}) AND pubyear is 2025'
    r3 = requests.get(s_url, headers=headers, params={"query": q, "count": 0})
    if r3.status_code == 200:
        print(f"2025 Count (via SID): {r3.json().get('search-results', {}).get('opensearch:totalResults')}")
    else:
        print(f"Search Loop Failed: {r3.status_code} - {r3.text}")
else:
    print(f"Error {r2.status_code}")
