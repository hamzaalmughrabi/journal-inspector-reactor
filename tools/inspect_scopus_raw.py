import requests
import json

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
url = "https://api.elsevier.com/content/search/scopus"
params = {
    "query": 'AFFIL(Zarqa University)',
    "apiKey": API_KEY,
    "httpAccept": "application/json",
    "count": 1
}

response = requests.get(url, params=params)
if response.status_code == 200:
    print(json.dumps(response.json(), indent=2))
else:
    print(f"Error: {response.status_code}")
