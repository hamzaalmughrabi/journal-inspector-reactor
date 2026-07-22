import requests

API_KEY = "96f72418145b6ed6c2e2b7b29956c8bd"
query = "AF-ID(60021671)"
url = "https://api.elsevier.com/content/search/scopus"
params = {
    "query": query,
    "apiKey": API_KEY,
    "httpAccept": "application/json",
    "count": 0
}

response = requests.get(url, params=params)
if response.status_code == 200:
    total = response.json().get('search-results', {}).get('opensearch:totalResults')
    print(f"Total results for AF-ID(60021671): {total}")
else:
    print(f"Error: {response.status_code}")
