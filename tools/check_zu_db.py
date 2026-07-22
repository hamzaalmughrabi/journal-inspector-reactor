import sqlite3
import json

DB_PATH = "scopus_cache.db"

def check_metrics():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute("SELECT key, value FROM zu_metrics")
            rows = cursor.fetchall()
            if not rows:
                print("No metrics found in zu_metrics table.")
                return
            for key, value in rows:
                print(f"{key}: {value}")
    except sqlite3.OperationalError as e:
        print(f"Table zu_metrics might not exist yet: {e}")

if __name__ == "__main__":
    check_metrics()
