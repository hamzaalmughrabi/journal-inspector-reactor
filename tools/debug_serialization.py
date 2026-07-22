import pandas as pd
import sqlite3
import json
import os
from datetime import datetime

DB_PATH = "scopus_cache.db"
path = "analysis_report_all.csv"

def get_report_details_sim(filename):
    try:
        df = pd.read_csv(filename, on_bad_lines='skip', engine='python')
        df.columns = df.columns.astype(str).str.strip()
        
        if 'AI Reasoning' in df.columns:
            df = df.rename(columns={'AI Reasoning': 'AI Agent Note'})
        
        enriched_records = []
        records = df.to_dict(orient='records')
        print(f"Processing {len(records)} records...")
        
        for i, row in enumerate(records):
            issn = row.get('ISSN')
            if issn:
                # Optimized: Connect once instead of in loop, but let's simulate the original first
                with sqlite3.connect(DB_PATH) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.execute("SELECT * FROM journal_health_current WHERE issn = ?", (issn,))
                    health = cursor.fetchone()
                    if health:
                        row['Status'] = health['ai_status']
                        row['AI Agent Note'] = health['ai_explanation']
                        row['Publication Count'] = health['publication_count']
                        row['Latest Year'] = health['latest_year']
            enriched_records.append(row)
            if i % 100 == 0:
                print(f"Processed {i} rows...")
        
        # Test JSON serialization
        print("Testing JSON serialization...")
        json_data = json.dumps(enriched_records)
        print("Serialization successful!")
        return True
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

get_report_details_sim(path)
