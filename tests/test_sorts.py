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

def test_sorts():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    sort_options = ["-coverdate", "coverdate", "-pubdate", "pubdate", "orig-load-date"]
    
    for sort in sort_options:
        print(f"\n--- Testing Sort: {sort} ---")
        params = {
            "query": f"AF-ID({AF_ID})",
            "count": 5,
            "sort": sort,
            "field": "dc:title,prism:coverDate"
        }
        try:
            r = requests.get(url, headers=headers, params=params, timeout=10)
            if r.status_code == 200:
                entries = r.json().get('search-results', {}).get('entry', [])
                for e in entries:
                    print(f"  [{e.get('prism:coverDate')}] {e.get('dc:title')[:50]}...")
            else:
                print(f"  Failed: {r.status_code}")
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    test_sorts()
