import sqlite3
import json
from datetime import datetime

DB_PATH = "scopus_cache.db"

def get_dashboard_metrics():
    """Aggregates data from the local database for the Executive Dashboard."""
    metrics = {
        "overview": {
            "total_publications_tracked": 0, # Note: This is publications we have counts for, not necessary all of them
            "total_active_journals": 0,
            "suspicious_journals_count": 0,
            "discontinued_journals_count": 0,
            "stable_journals_count": 0
        },
        "trends": {
            "publications_per_year": {},
            "journals_with_zero_recent": 0
        }
    }
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            # 1. Total Journals & Discontinued
            cursor = conn.execute("SELECT is_discontinued, COUNT(*) FROM journal_cache GROUP BY is_discontinued")
            for row in cursor.fetchall():
                if row[0] == 1:
                    metrics["overview"]["discontinued_journals_count"] = row[1]
                else:
                    metrics["overview"]["total_active_journals"] += row[1]
                    
            # 2. Risk Statuses from AI logic (stored in journal_health_current if available)
            # For now, we aggregate from the cache if health_current isn't fully populated
            cursor = conn.execute("SELECT ai_status, COUNT(*) FROM journal_health_current GROUP BY ai_status")
            for row in cursor.fetchall():
                status = row[0]
                count = row[1]
                if status == "Suspicious":
                    metrics["overview"]["suspicious_journals_count"] += count
                elif status == "Stable":
                    metrics["overview"]["stable_journals_count"] += count

            # 3. Aggregate Yearly Publications across all cached journals
            cursor = conn.execute("SELECT yearly_data FROM journal_cache WHERE yearly_data IS NOT NULL AND yearly_data != '[]'")
            all_yearly_data = cursor.fetchall()
            
            yearly_totals = {}
            for row in all_yearly_data:
                try:
                    data = json.loads(row[0])
                    # Ensure it's a list
                    if not isinstance(data, list): continue
                    
                    recent_zero_flag = False
                    for entry in data:
                        year = entry.get("year")
                        count = entry.get("count", 0)
                        if count is None: count = 0
                        
                        if year:
                            yearly_totals[year] = yearly_totals.get(year, 0) + count
                            metrics["overview"]["total_publications_tracked"] += count
                            
                except json.JSONDecodeError:
                    continue
                    
            metrics["trends"]["publications_per_year"] = yearly_totals

    except sqlite3.OperationalError:
        pass # DB might not be fully initialized yet
        
    return metrics

if __name__ == "__main__":
    m = get_dashboard_metrics()
    print(json.dumps(m, indent=2))
