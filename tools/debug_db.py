import sqlite3

db_path = "scopus_cache.db"
try:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        print(f"Tables in {db_path}: {tables}")
        
        for table in tables:
            print(f"\nSchema for {table}:")
            cursor = conn.execute(f"PRAGMA table_info({table})")
            for col in cursor.fetchall():
                print(col)
except Exception as e:
    print(f"Error: {e}")
