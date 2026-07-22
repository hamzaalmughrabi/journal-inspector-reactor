import sqlite3
import json

conn = sqlite3.connect('data/scopus_cache.db')
cursor = conn.cursor()

issns = ["2041-1723", "2045-2322", "2158-3226", "1307-5543"]
for issn in issns:
    print(f"--- ISSN: {issn} ---")
    cursor.execute("SELECT display_name, yearly_data FROM journal_cache WHERE issn = ?", (issn,))
    row = cursor.fetchone()
    if row:
        print(f"Name: {row[0]}")
        print(f"Yearly Data: {row[1]}")
    else:
        # Search without hyphen
        norm_issn = issn.replace("-", "")
        cursor.execute("SELECT display_name, yearly_data FROM journal_cache WHERE issn = ?", (norm_issn,))
        row = cursor.fetchone()
        if row:
            print(f"Name: {row[0]}")
            print(f"Yearly Data: {row[1]}")
        else:
            print("Not found in cache.")

conn.close()
