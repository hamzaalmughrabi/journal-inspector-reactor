import requests
import json

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
url = "https://api.elsevier.com/content/search/author"
params = {
    "query": 'AUTHLASTNAME(Al-Zu’bi) AND AFFIL(Zarqa)',
    "apiKey": API_KEY,
    "httpAccept": "application/json"
}

response = requests.get(url, params=params)
if response.status_code == 200:
    data = response.json()
    entries = data.get('search-results', {}).get('entry', [])
    for entry in entries:
        affil = entry.get('affiliation-current', {})
        author_id = entry.get('dc:identifier', '').replace('AUTHOR_ID:', '')
        print(f"Author: {entry.get('preferred-name', {}).get('surname')}, Affil: {affil.get('affiliation-name')}, ID: {author_id}")
else:
    print(f"Error: {response.status_code}")
