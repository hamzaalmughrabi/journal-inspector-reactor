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

def find_best_sort():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    # Common Scopus sort keys
    sorts = ["-pubdate", "orig-load-date", "-coverdate", "relevance"]
    
    for s in sorts:
        print(f"\nSORT: {s}")
        params = {
            "query": f"AF-ID({AF_ID})",
            "count": 3,
            "sort": s,
            "field": "dc:title,prism:coverDate"
        }
        try:
            r = requests.get(url, headers=headers, params=params, timeout=10)
            if r.status_code == 200:
                entries = r.json().get('search-results', {}).get('entry', [])
                for e in entries:
                    print(f"  [{e.get('prism:coverDate')}] {e.get('dc:title')[:70]}...")
            else:
                print(f"  Error {r.status_code}")
        except:
            print("  Exception")

if __name__ == "__main__":
    find_best_sort()
