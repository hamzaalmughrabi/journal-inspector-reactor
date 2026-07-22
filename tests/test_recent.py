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

def test_recent():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    params = {
        "query": f"AF-ID({AF_ID})",
        "count": 5,
        "sort": "-coverdate",
        "field": "dc:title,dc:creator,prism:publicationName,prism:coverDate,prism:doi"
    }
    r = requests.get(url, headers=headers, params=params)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        entries = r.json().get('search-results', {}).get('entry', [])
        print(f"Papers found: {len(entries)}")
        for e in entries:
            print(f"- {e.get('dc:title')} ({e.get('prism:coverDate')})")
    else:
        print(r.text)

if __name__ == "__main__":
    test_recent()
