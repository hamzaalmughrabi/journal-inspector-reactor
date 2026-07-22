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

def deep_inspect_sorts():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    # Try multiple variations
    variations = [
        "-pubdate", 
        "-coverdate", 
        "orig-load-date", 
        "-orig-load-date",
        "coverDate,desc",
        "pubDate,desc",
        "date"
    ]
    
    for v in variations:
        print(f"\nQUERYING WITH SORT: {v}")
        params = {
            "query": f"AF-ID({AF_ID})",
            "count": 3,
            "sort": v,
            "field": "dc:title,prism:coverDate"
        }
        try:
            r = requests.get(url, headers=headers, params=params, timeout=10)
            if r.status_code == 200:
                entries = r.json().get('search-results', {}).get('entry', [])
                for e in entries:
                    print(f"  [{e.get('prism:coverDate')}] {e.get('dc:title')[:60]}...")
            else:
                print(f"  FAILED ({r.status_code})")
        except:
            print("  EXCEPTION")

if __name__ == "__main__":
    deep_inspect_sorts()
