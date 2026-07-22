import sqlite3

db = "scopus_cache.db"
conn = sqlite3.connect(db)
cursor = conn.execute("SELECT key, value FROM zu_metrics WHERE key = 'subject_areas'")
row = cursor.fetchone()
if row:
    print(f"KEY: {row[0]}")
    print(f"VALUE: {row[1]}")
else:
    print("subject_areas key not found in DB")
conn.close()
