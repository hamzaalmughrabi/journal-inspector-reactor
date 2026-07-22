import requests
import json

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
AFFIL_ID = "60069352"
url = f"https://api.elsevier.com/content/affiliation/affiliation_id/{AFFIL_ID}"
params = {
    "apiKey": API_KEY,
    "httpAccept": "application/json"
}

response = requests.get(url, params=params)
if response.status_code == 200:
    data = response.json()
    name = data.get('affiliation-retrieval-response', {}).get('affiliation-name')
    print(f"Verified ID {AFFIL_ID}: {name}")
else:
    print(f"Error: {response.status_code}")
    print(response.text)
