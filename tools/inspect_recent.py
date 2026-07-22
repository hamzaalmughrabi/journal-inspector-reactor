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

KEYS = load_keys()
AF_ID = "60042753"

def inspect_2026():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    # Query for 2025/2026 specifically
    params = {
        "query": f"AF-ID({AF_ID}) AND PUBYEAR IS 2024",
        "count": 5,
        "sort": "-coverdate",
        "field": "dc:title,prism:coverDate,prism:publicationName"
    }
    r = requests.get(url, headers=headers, params=params)
    print(f"Status 2024: {r.status_code}")
    if r.status_code == 200:
        entries = r.json().get('search-results', {}).get('entry', [])
        print(f"Found {len(entries)} papers in 2024")
        for e in entries:
             print(f"- [{e.get('prism:coverDate')}] {e.get('dc:title')[:60]}")
             
    params["query"] = f"AF-ID({AF_ID}) AND PUBYEAR IS 2025"
    r = requests.get(url, headers=headers, params=params)
    print(f"\nStatus 2025: {r.status_code}")
    if r.status_code == 200:
        entries = r.json().get('search-results', {}).get('entry', [])
        print(f"Found {len(entries)} papers in 2025")
        for e in entries:
             print(f"- [{e.get('prism:coverDate')}] {e.get('dc:title')[:60]}")

if __name__ == "__main__":
    inspect_2026()
