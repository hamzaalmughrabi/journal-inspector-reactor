import sqlite3
import sys
import os

def flush_issn(issn):
    dbs = ["scopus_cache.db", "journal_cache.db"] # Check both just in case
    cleaned = False
    issn_norm = issn.replace("-", "")
    
    for db_name in dbs:
        if not os.path.exists(db_name):
            continue
        try:
            conn = sqlite3.connect(db_name)
            cursor = conn.cursor()
            
            # Target all potential tables
            tables = ["journal_cache", "journal_health_current", "journal_health_history", "journal_alerts", "journal_data"]
            
            for table in tables:
                try:
                    cursor.execute(f"DELETE FROM {table} WHERE issn = ?", (issn,))
                    cursor.execute(f"DELETE FROM {table} WHERE issn = ?", (issn_norm,))
                    if conn.total_changes > 0:
                        cleaned = True
                except:
                    pass
            
            if cleaned:
                print(f"✅ Cleaned {issn} from {db_name}")
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"❌ Error cleaning {db_name}: {e}")
            
    if not cleaned:
        print(f"ℹ️ ISSN {issn} not found or already clean.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: py flush.py <ISSN>")
        sys.argv.append(input("Enter ISSN to flush: "))
    
    for arg in sys.argv[1:]:
        flush_issn(arg.strip())
