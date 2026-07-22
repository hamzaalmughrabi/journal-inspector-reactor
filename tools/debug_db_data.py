import sqlite3

db_path = "scopus_cache.db"
try:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM journal_health_current;")
        count = cursor.fetchone()[0]
        print(f"Total rows in journal_health_current: {count}")
        
        if count > 0:
            cursor = conn.execute("SELECT * FROM journal_health_current LIMIT 5;")
            rows = cursor.fetchall()
            for row in rows:
                print(row)
except Exception as e:
    print(f"Error: {e}")
