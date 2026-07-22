import requests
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

# Test: 3 Biotech and Nature via Serial Title API batching
issns = ["2190-572X", "0028-0836"]
issn_param = ",".join(issns)
url = "https://api.elsevier.com/content/serial/title" # Base serial endpoint

params = {
    "issn": issn_param,
    "view": "ENHANCED" # Request full yearly data for batch
}

print(f"DEBUG: Batch Querying {url} with ISSNs: {issn_param}...")
r = requests.get(url, headers=headers, params=params)

if r.status_code == 200:
    data = r.json()
    entries = data.get('serial-metadata-response', {}).get('entry', [])
    print(f"LOADED {len(entries)} journals in ONE REQUEST:")
    for entry in entries:
        title = entry.get('dc:title')
        issn = entry.get('prism:issn') or entry.get('prism:eIssn')
        status = entry.get('source-status')
        print(f"  - {title} (ISSN: {issn}) | Status: {status}")
else:
    print(f"ERROR {r.status_code}: {r.text}")
