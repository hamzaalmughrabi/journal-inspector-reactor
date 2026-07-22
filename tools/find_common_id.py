import requests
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
url = "https://api.elsevier.com/content/search/author"

for api_key in keys:
    headers = {
        "X-ELS-APIKey": api_key,
        "httpAccept": "application/json"
    }
    params = {
        "query": 'AFFIL(Zarqa University)',
        "count": 20
    }
    
    print(f"Trying key: {api_key[:8]}...")
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        entries = data.get('search-results', {}).get('entry', [])
        ids = {}
        for entry in entries:
            affil = entry.get('affiliation-current', {})
            name = affil.get('affiliation-name')
            afid = affil.get('affiliation-id')
            if afid:
                ids[afid] = ids.get(afid, 0) + 1
                print(f"Author: {entry.get('preferred-name', {}).get('surname')}, Affil: {name}, ID: {afid}")
        
        if ids:
            best_id = max(ids, key=ids.get)
            print(f"\nMOST FREQUENT ID: {best_id} ({ids[best_id]} authors)")
            # Verify this ID with a scopus search count
            exit(0)
    else:
        print(f"Error {response.status_code}")

print("Failed to find common ID.")
