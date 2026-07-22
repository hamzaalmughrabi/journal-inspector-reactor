import sqlite3
import json

conn = sqlite3.connect('scopus_cache.db')
cursor = conn.cursor()

issns = ["2041-1723", "2045-2322", "2158-3226", "1307-5543"]
for issn in issns:
    print(f"--- ISSN: {issn} ---")
    cursor.execute("SELECT source_name, metrics_json FROM source_metrics WHERE source_id = ?", (issn,))
    row = cursor.fetchone()
    if row:
        print(f"Name: {row[0]}")
        print(f"Metrics: {row[1]}")
    else:
        print("Not found in cache.")

conn.close()
