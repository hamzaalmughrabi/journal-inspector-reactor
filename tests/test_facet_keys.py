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

def test_facet_permission():
    keys = load_keys()
    url = "https://api.elsevier.com/content/search/scopus"
    afid = "60042753"
    
    for i, key in enumerate(keys):
        headers = {"X-ELS-APIKey": key, "httpAccept": "application/json"}
        params = {"query": f"AF-ID({afid})", "facets": "subjarea(count=5)", "count": 1}
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 200:
                print(f"Key {i} ({key[:8]}...): SUCCESS")
                data = response.json()
                facets = data.get('search-results', {}).get('facet')
                if facets:
                    print(f"  Facets found: Yes")
                    return key
                else:
                    print(f"  Facets found: No (Empty response)")
            else:
                print(f"Key {i}: FAILED ({response.status_code}) - {response.text}")
        except Exception as e:
            print(f"Key {i}: ERROR - {e}")
    return None

if __name__ == "__main__":
    test_facet_permission()
