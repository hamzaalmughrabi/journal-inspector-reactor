import requests
import json

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
url = "https://api.elsevier.com/content/search/affiliation"
params = {
    "query": 'affil(Zarqa University)',
    "apiKey": API_KEY,
    "httpAccept": "application/json"
}

response = requests.get(url, params=params)
if response.status_code == 200:
    data = response.json()
    print(json.dumps(data, indent=2))
else:
    print(f"Error: {response.status_code}")
    print(response.text)
