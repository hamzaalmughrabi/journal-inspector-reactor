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

# Test Batch: 3 Biotech (2190-572X) and Nature (0028-0836)
issns = ["2190-572X", "0028-0836"]
query = " OR ".join([f"ISSN({i})" for i in issns])
query = f"({query}) AND PUBYEAR IS 2025"

url = "https://api.elsevier.com/content/search/scopus"
params = {
    "query": query,
    "facets": "issn(count=100)", # Request ISSN facets
    "count": 0 # We only want facet counts
}

print(f"DEBUG: Querying {url} with batch query...")
r = requests.get(url, headers=headers, params=params)

if r.status_code == 200:
    data = r.json()
    print("FACET RESULTS:")
    facets = data.get('search-results', {}).get('facet', [])
    for f in facets:
        if f.get('@name') == 'issn':
            for category in f.get('category', []):
                print(f"  ISSN: {category.get('label')} -> Count: {category.get('@count')}")
else:
    print(f"ERROR {r.status_code}: {r.text}")
