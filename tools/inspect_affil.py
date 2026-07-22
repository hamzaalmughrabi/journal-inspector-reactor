import requests
import json
import sys

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
author_id = sys.argv[2] if len(sys.argv) > 2 else "57190100778" 

url = "https://api.elsevier.com/content/search/scopus"
headers = {"X-ELS-APIKey": API_KEY, "httpAccept": "application/json"}
params = {"query": f"AU-ID({author_id})", "count": 1, "sort": "-coverDate"}

resp = requests.get(url, headers=headers, params=params)
if resp.status_code == 200:
    entry = resp.json().get('search-results', {}).get('entry', [{}])[0]
    affils = entry.get('affiliation', [])
    if not isinstance(affils, list): affils = [affils]
    print(f"Author: {author_id}")
    print(f"Title: {entry.get('dc:title')}")
    print("Affiliations in latest paper:")
    for i, a in enumerate(affils):
        print(f"  {i}: {a.get('affilname')} (ID: {a.get('afid')})")
else:
    print(f"Error: {resp.status_code}")
