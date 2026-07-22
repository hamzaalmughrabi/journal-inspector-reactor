import os
import requests
import json
import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv('DATABASE_URL')

conn = psycopg2.connect(DB_URL)
cur = conn.cursor()
cur.execute("SELECT api_key, inst_token, base_url FROM scopus_settings LIMIT 1")
settings = cur.fetchone()
api_key, inst_token, base_url = settings[0], settings[1], settings[2]
if not base_url: base_url = "https://api.elsevier.com/content/search/scopus"

headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
if inst_token: headers["X-ELS-Insttoken"] = inst_token
params = {"query": f"EID(2-s2.0-105031486792)"}

resp = requests.get(base_url, headers=headers, params=params)
data = resp.json()
print(json.dumps(data, indent=2))
