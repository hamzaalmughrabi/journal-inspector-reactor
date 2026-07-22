import requests
import json

def test_citation_years():
    key = "96f72418145b6ed6c2e2b7b29956c8bd"
    headers = {"httpAccept": "application/json", "X-ELS-APIKey": key}
    author_id = "57197842391"
    url = "https://api.elsevier.com/content/search/scopus"
    
    years = [2022, 2023, 2024, 2025, 2026]
    for year in years:
        # REFAUID searches for documents citing the given author ID
        query = f"REFAUID({author_id}) AND PUBYEAR IS {year}"
        params = {"query": query, "count": 0}
        resp = requests.get(url, params=params, headers=headers)
        if resp.status_code == 200:
            total = resp.json().get('search-results', {}).get('opensearch:totalResults', '0')
            print(f"Citations in {year}: {total}")
        else:
            print(f"Error in {year}: {resp.status_code}")

if __name__ == "__main__":
    test_citation_years()
