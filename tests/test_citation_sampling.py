import requests
import json

api_key = "96f72418145b6ed6c2e2b7b29956c8bd"
issn = "00014338" # Atmospheric and Oceanic Physics
year = 2022

url = "https://api.elsevier.com/content/search/scopus"
headers = {
    "X-ELS-APIKey": api_key,
    "Accept": "application/json"
}
# Fetch top 5 cited papers for this year
params = {
    "query": f"ISSN({issn}) AND PUBYEAR IS {year}",
    "count": 5,
    "sort": "-citedby-count" 
}

response = requests.get(url, headers=headers, params=params)
if response.status_code == 200:
    data = response.json()
    results = data.get('search-results', {}).get('entry', [])
    for entry in results:
        title = entry.get('dc:title')
        cited_by = entry.get('citedby-count')
        print(f"Title: {title} | Citations: {cited_by}")
else:
    print(f"Error: {response.status_code}")
    print(response.text)
