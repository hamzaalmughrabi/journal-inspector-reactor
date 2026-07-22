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

def verify_query():
    keys = load_keys()
    key = keys[0]
    url = "https://api.elsevier.com/content/search/scopus"
    
    # Try different query formats
    queries = [
        "AF-ID(60042753)",
        "AF-ID(60042753) AND SUBJAREA(COMP)",
        "AF-ID(60042753) AND LIMIT-TO(SUBJAREA, \"COMP\")",
        "AF-ID(60042753) AND SUBJTERMS(2600)", # 2600 is COMP
        "(AF-ID(60042753)) AND (SUBJAREA(COMP))"
    ]
    
    for q in queries:
        params = {"query": q, "count": 0}
        headers = {"X-ELS-APIKey": key, "httpAccept": "application/json"}
        try:
            r = requests.get(url, headers=headers, params=params, timeout=10)
            if r.status_code == 200:
                count = r.json().get('search-results', {}).get('opensearch:totalResults')
                print(f"Query: {q} -> Count: {count}")
            else:
                print(f"Query: {q} -> FAILED ({r.status_code})")
        except:
            print(f"Query: {q} -> ERROR")

if __name__ == "__main__":
    verify_query()
