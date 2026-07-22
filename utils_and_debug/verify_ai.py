import sqlite3
import json
from datetime import datetime
import numpy as np
from app import CacheManager, calculate_health_vector, ai_classify_risk

DB_PATH = "scopus_cache.db"

# --- Verification Logic ---
print("--- Starting AI Agent Verification ---")

# 1. Initialize DB via CacheManager
cache = CacheManager(DB_PATH)
print("Database initialized via CacheManager.")

# 2. Setup Dummy Data
test_issn = "9999-9999"
stable_counts = [{"year": 2021, "count": 100}, {"year": 2022, "count": 105}, {"year": 2023, "count": 102}]
dead_counts = [{"year": 2021, "count": 100}, {"year": 2022, "count": 0}, {"year": 2023, "count": 0}]

# 3. Reset health record for test_issn
with sqlite3.connect(DB_PATH) as conn:
    conn.execute("DELETE FROM journal_health_current WHERE issn = ?", (test_issn,))
    conn.execute("DELETE FROM journal_alerts WHERE issn = ?", (test_issn,))
    conn.execute("DELETE FROM journal_cache WHERE issn = ?", (test_issn,))
    conn.commit()

# 4. Trigger Stable status
# We use cache.set because it triggers update_health_and_alerts internally
print("Step 1: Setting stable data...")
cache.set(test_issn, {
    "display_name": "Test Journal",
    "source_status": "Active",
    "yearly_data": stable_counts,
    "is_discontinued": False
})

with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.execute("SELECT ai_status FROM journal_health_current WHERE issn = ?", (test_issn,))
    s1 = cursor.fetchone()[0]
    print(f"Current Status: {s1}")

# 5. Trigger Dead status (Transitions from Stable to Dead)
print("Step 2: Setting dead data (simulated 2-year gap)...")
cache.set(test_issn, {
    "display_name": "Test Journal",
    "source_status": "Active",
    "yearly_data": dead_counts,
    "is_discontinued": False
})

with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.execute("SELECT ai_status FROM journal_health_current WHERE issn = ?", (test_issn,))
    s2 = cursor.fetchone()[0]
    print(f"New Status: {s2}")

# 6. Check if alert was triggered
with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.execute("SELECT * FROM journal_alerts WHERE issn = ?", (test_issn,))
    alert = cursor.fetchone()
    if alert:
        print(f"SUCCESS: Alert detected! {alert}")
    else:
        print("FAILURE: No alert detected.")

# 7. Verify Table Schema Existence
with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('journal_health_current', 'journal_alerts', 'journal_health_history')")
    tables = [r[0] for r in cursor.fetchall()]
    print(f"Tables verified in DB: {tables}")

print("--- Verification Complete ---")
