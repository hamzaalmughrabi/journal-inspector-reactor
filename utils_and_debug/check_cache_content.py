import sqlite3
import json

def check_cache(issn=None):
    conn = sqlite3.connect("scopus_cache.db")
    if issn:
        cursor = conn.execute("SELECT issn, display_name, yearly_data FROM journal_cache WHERE issn = ?", (issn,))
    else:
        cursor = conn.execute("SELECT issn, display_name, yearly_data FROM journal_cache WHERE display_name != 'Unknown' LIMIT 10")
    for row in cursor:
        print(f"ISSN: {row[0]}")
        print(f"Name: {row[1]}")
        print(f"Data: {row[2]}")
        print("-" * 20)
    conn.close()

if __name__ == "__main__":
    import sys
    check_cache(sys.argv[1] if len(sys.argv) > 1 else None)
