import requests
import json

keys = [
    "96f72418145b6ed6c2e2b7b29956c8bd",
    "0bb472116735bd7406fea620c35175c7",
    "4f9c75e12995d29b3c493d302ea05d8c",
    "e0f72af7bce095e7441539b6f6c77a71",
    "d53c40d8f8b2faab53232ba2a32830a3",
    "45ea374f3896765b4fe6cf36f651dca9",
    "baf460c9f372b95f22dffd97679b6bcf",
    "fef8b575aa49269a6ab9e192a0da3b7b",
    "441c67465dbf8aa91924881853ea0b6f",
    "a984a2bebd8b6e1ec68245ed0c405c06"
]

def test_queries():
    key = "96f72418145b6ed6c2e2b7b29956c8bd"
    headers = {"httpAccept": "application/json", "X-ELS-APIKey": key}
    url = "https://api.elsevier.com/content/search/scopus"
    
    queries = [
        f"AU-ID(57197842391)",
        f"AUTHOR-ID(57197842391)",
        f'AU-ID("57197842391")',
        f"AU-ID(57197842391)"
    ]
    
    for q in queries:
        resp = requests.get(url, params={"query": q, "count": 1}, headers=headers)
        print(f"Query '{q}': {resp.status_code}")
        if resp.status_code == 200:
            print(f"  Total Results: {resp.json().get('search-results', {}).get('opensearch:totalResults')}")

    # Test Author Retrieval
    url_ret = "https://api.elsevier.com/content/author/author_id/57197842391"
    resp_ret = requests.get(url_ret, params={"apiKey": key}, headers=headers)
    print(f"Key {key[:8]}... (Author Retrieval): {resp_ret.status_code}")

if __name__ == "__main__":
    test_queries()
