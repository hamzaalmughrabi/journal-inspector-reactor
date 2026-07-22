import requests
import json

api_key = "96f72418145b6ed6c2e2b7b29956c8bd"
issn = "00014338" # Atmospheric and Oceanic Physics

# Try the collection-based URL
url = "https://api.elsevier.com/content/serial/title"
headers = {
    "X-ELS-APIKey": api_key,
    "Accept": "application/json"
}
params = {
    "view": "STANDARD",
    "issn": issn
}

response = requests.get(url, headers=headers, params=params)
if response.status_code == 200:
    print(json.dumps(response.json(), indent=2))
else:
    print(f"Error: {response.status_code}")
    print(response.text)
