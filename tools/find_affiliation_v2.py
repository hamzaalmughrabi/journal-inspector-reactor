import requests
import json

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
url = "https://api.elsevier.com/content/search/scopus"
params = {
    "query": 'AFFIL(Zarqa University)',
    "apiKey": API_KEY,
    "httpAccept": "application/json",
    "count": 5
}

response = requests.get(url, params=params)
if response.status_code == 200:
    data = response.json()
    results = data.get('search-results', {}).get('entry', [])
    for entry in results:
        affiliations = entry.get('affiliation', [])
        for aff in affiliations:
            print(f"Name: {aff.get('affilname')}, ID: {aff.get('afid')}")
else:
    print(f"Error: {response.status_code}")
    print(response.text)
