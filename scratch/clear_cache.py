import sqlite3

def clear_cache(issn):
    db_path = "data/scopus_cache.db"
    conn = sqlite3.connect(db_path)
    try:
        # Normalize ISSN as the code does
        norm_issn = issn.replace("-", "").upper()
        # Delete from main cache
        # Trying both formatted and normalized just in case
        conn.execute("DELETE FROM journal_cache WHERE issn = ?", (norm_issn,))
        conn.execute("DELETE FROM journal_cache WHERE issn = ?", (issn,))
        # Also clear health cache
        conn.execute("DELETE FROM journal_health_current WHERE issn = ?", (norm_issn,))
        conn.execute("DELETE FROM journal_health_current WHERE issn = ?", (issn,))
        conn.commit()
        print(f"Cache cleared for {issn} and {norm_issn}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    clear_cache("2146-4405")
