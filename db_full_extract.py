import sqlite3
import json

# Try both potential database locations
db_paths = ["data/scopus_cache.db", "scopus_cache.db"]

issns = ["2041-1723", "2752-6798", "2053-1583", "2515-9321", "1040-2446", "1530-9320", "1544-1458", "0730-0301", "2158-3226", "0001-3072", "1549-6325", "1307-5543"]

results = {}

for db_path in db_paths:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check table names first
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        
        for issn in issns:
            norm_issn = issn.replace("-", "")
            found = False
            for table in tables:
                col_name = "issn" if "journal_cache" in table else "source_id"
                query = f"SELECT * FROM {table} WHERE {col_name} = ?"
                cursor.execute(query, (issn,))
                row = cursor.fetchone()
                if not row:
                    cursor.execute(query, (norm_issn,))
                    row = cursor.fetchone()
                
                if row:
                    results[issn] = {"db": db_path, "table": table, "data": row}
                    found = True
                    break
        conn.close()
    except Exception as e:
        print(f"Error checking {db_path}: {e}")

print(json.dumps(results, indent=2))
