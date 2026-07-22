import requests, os
from dotenv import load_dotenv
import psycopg2
load_dotenv()

conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute('SELECT api_key, inst_token, base_url, af_id FROM scopus_settings LIMIT 1')
s = cur.fetchone()
api_key, inst_token, base_url, af_id = s[0], s[1], s[2], s[3]
if not base_url: base_url = 'https://api.elsevier.com/content/search/scopus'

headers = {'X-ELS-APIKey': api_key, 'httpAccept': 'application/json'}
if inst_token: headers['X-ELS-Insttoken'] = inst_token

def test_query(q):
    print(f"Query: {q}")
    r = requests.get(base_url, headers=headers, params={'query': q, 'count': 1})
    if r.status_code == 200:
        data = r.json()
        print(" SUCCESS - totalResults:", data.get('search-results', {}).get('opensearch:totalResults'))
    else:
        print(" FAILED:", r.text[:200])

test_query(f"AF-ID({af_id}) AND ORIG-LOAD-DATE AFT 1735689600") # 2025-01-01
test_query(f"AF-ID({af_id}) AND ORIG-LOAD-DATE AFT 1704067200 AND ORIG-LOAD-DATE BEF 1735689600")
test_query(f"AF-ID({af_id}) AND LOAD-DATE AFT 2025-01-01")
test_query(f"AF-ID({af_id}) AND PUBYEAR > 2024")
