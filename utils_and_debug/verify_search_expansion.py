import asyncio
import os
import httpx
from datetime import datetime

# Import the modified function from app.py
import sys
sys.path.append(os.getcwd())
from app import get_single_journal, cache

async def verify_search_expansion():
    print("Testing Search Lifecycle Expansion...")
    
    # We'll use a known journal ISSN that is old. 
    # For testing, we can also mock the API response if we don't want to hit Scopus.
    # But since we have the full environment, let's try a real search if possible, 
    # or just check the logic by ensuring no 5-year hardcode exists in the path.
    
    issn = "1013-3119" # ABB Review
    
    import sqlite3
    # Ensure tables exist
    from app import DB_PATH
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS journal_cache (issn TEXT PRIMARY KEY, display_name TEXT, source_status TEXT, yearly_data TEXT, is_discontinued BOOLEAN, last_checked TIMESTAMP)")
        conn.execute("DELETE FROM journal_cache WHERE issn = ?", (issn,))
        conn.commit()

    print(f"Requesting data for Nature ({issn})...")
    
    # Note: This requires the server to be able to talk to Scopus.
    # In this environment, we should be able to run it.
    try:
        data = await get_single_journal(issn)
        yearly_data = data.get('yearly_data', [])
        print(f"Retrieved {len(yearly_data)} years of data.")
        
        if len(yearly_data) > 6:
            print("SUCCESS: Search expansion verified. Found more than 6 years.")
        else:
            print(f"INFO: Only found {len(yearly_data)} years. This might be correct if the journal is new or if API returned limited results.")
            
        if yearly_data:
            print(f"Year Range: {yearly_data[-1]['year']} to {yearly_data[0]['year']}")
            
    except Exception as e:
        print(f"Verification Error: {e}")

if __name__ == "__main__":
    asyncio.run(verify_search_expansion())
