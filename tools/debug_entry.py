import requests
from collections import Counter

def debug_author_all_creators():
    key = "96f72418145b6ed6c2e2b7b29956c8bd"
    headers = {"httpAccept": "application/json", "X-ELS-APIKey": key}
    author_id = "57197842391"
    url = "https://api.elsevier.com/content/search/scopus"
    
    all_creators = []
    
    # Page 1 (0-24)
    resp = requests.get(url, params={"query": f"AU-ID({author_id})", "count": 25, "start": 0}, headers=headers)
    if resp.status_code == 200:
        all_creators.extend([e.get('dc:creator') for e in resp.json().get('search-results', {}).get('entry', [])])
        
        # Page 2 (25-49)
        resp = requests.get(url, params={"query": f"AU-ID({author_id})", "count": 25, "start": 25}, headers=headers)
        if resp.status_code == 200:
            all_creators.extend([e.get('dc:creator') for e in resp.json().get('search-results', {}).get('entry', [])])
            
            # Page 3 (50+)
            resp = requests.get(url, params={"query": f"AU-ID({author_id})", "count": 25, "start": 50}, headers=headers)
            if resp.status_code == 200:
                all_creators.extend([e.get('dc:creator') for e in resp.json().get('search-results', {}).get('entry', [])])

    all_creators = [c for c in all_creators if c]
    print(f"Total entries analyzed: {len(all_creators)}")
    counts = Counter(all_creators)
    for name, count in counts.most_common(20):
        print(f"  {name}: {count}")

if __name__ == "__main__":
    debug_author_all_creators()
