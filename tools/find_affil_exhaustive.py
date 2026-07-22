import requests
import json
import os

def load_keys():
    keys = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for line in f:
                k = line.strip()
                if k and not k.startswith("#"):
                    keys.append(k)
    return keys

keys = load_keys()
url = "https://api.elsevier.com/content/search/scopus"

for api_key in keys:
    headers = {
        "X-ELS-APIKey": api_key,
        "httpAccept": "application/json"
    }
    params = {
        "query": 'AFFIL(Zarqa University)',
        "count": 1
    }
    
    print(f"Trying key: {api_key[:8]}...")
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        entry = data.get('search-results', {}).get('entry', [{}])[0]
        affils = entry.get('affiliation', [])
        for aff in affils:
            if "Zarqa University" in aff.get('affilname', ''):
                # Try to get ID from href if not direct
                href = aff.get('@href', '')
                if 'affiliation_id/' in href:
                    afid = href.split('affiliation_id/')[-1]
                    print(f"SUCCESS! Affiliation: {aff.get('affilname')}, ID: {afid}")
                    exit(0)
                # Sometimes it is in another field
                print(f"Found match but no ID in href: {aff}")
        print("Match found but ID hidden in snippet.")
    else:
        print(f"Error {response.status_code} with key {api_key[:8]}")

print("Failed to find ID directly in search snippet.")
