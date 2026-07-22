import requests
import os
from datetime import datetime

def load_keys():
    keys = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for line in f:
                k = line.strip()
                if k and not k.startswith("#"):
                    keys.append(k)
    return keys

KEYS = load_keys()
AF_ID = "60042753"

def fetch_truly_latest():
    url = "https://api.elsevier.com/content/search/scopus"
    api_key = KEYS[0] if KEYS else ""
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    
    current_year = datetime.now().year
    all_papers = []
    
    # Check current year down to 3 years ago
    for year in range(current_year, current_year - 5, -1):
        print(f"Checking {year}...")
        params = {
            "query": f"AF-ID({AF_ID}) AND PUBYEAR IS {year}",
            "count": 5 - len(all_papers),
            "sort": "-coverdate",
            "field": "dc:title,dc:creator,prism:publicationName,prism:coverDate,prism:doi"
        }
        try:
            r = requests.get(url, headers=headers, params=params, timeout=10)
            if r.status_code == 200:
                entries = r.json().get('search-results', {}).get('entry', [])
                if entries and "error" not in entries[0]:
                    for e in entries:
                        all_papers.append({
                            "title": e.get('dc:title', 'No Title'),
                            "author": e.get('dc:creator', 'Unknown'),
                            "journal": e.get('prism:publicationName', 'N/A'),
                            "date": e.get('prism:coverDate', str(year)),
                            "doi": e.get('prism:doi', '')
                        })
            if len(all_papers) >= 5:
                break
        except:
            pass
            
    print(f"\nFinal Result ({len(all_papers)} papers):")
    for p in all_papers:
        print(f"- [{p['date']}] {p['title']}")

if __name__ == "__main__":
    fetch_truly_latest()
