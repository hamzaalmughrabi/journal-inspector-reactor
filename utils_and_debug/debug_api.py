import requests
from datetime import datetime

ELSEVIER_API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"

def debug_scopus():
    headers = {"X-ELS-APIKey": ELSEVIER_API_KEY}
    base_url = "https://api.elsevier.com/content/search/scopus"
    
    # Test query for a common journal
    query = 'SOURCE-ID(12100) AND pubyear is 2025'
    params = {"query": query, "count": 0, "httpAccept": "application/json"}
    
    print(f"DEBUG: Querying {base_url}...")
    try:
        r = requests.get(base_url, headers=headers, params=params, timeout=10)
        print(f"STATUS CODE: {r.status_code}")
        print("HEADERS:")
        for k, v in r.headers.items():
            if 'x-els' in k.lower() or 'quota' in k.lower() or 'limit' in k.lower():
                print(f"  {k}: {v}")
        
        if r.status_code == 200:
            print("DATA:")
            print(r.json().get('search-results', {}).get('opensearch:totalResults', 'N/A'))
        else:
            print(f"ERROR BODY: {r.text[:200]}")
            
    except Exception as e:
        print(f"EXCEPTION: {e}")

if __name__ == "__main__":
    debug_scopus()
