import asyncio
import httpx
import os
from datetime import datetime

# Mimicking the logic from app.py
async def simulate_phase26_recovery(issn):
    # Setup
    if os.path.exists("keys.txt"):
        with open("keys.txt", 'r') as f:
            keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    else:
        print("No keys found")
        return

    key = keys[0]
    headers = {"X-ELS-APIKey": key, "httpAccept": "application/json"}
    
    # Phase 1: Serial Metadata
    url_serial = "https://api.elsevier.com/content/serial/title"
    params_serial = {"issn": issn, "view": "STANDARD"}
    
    async with httpx.AsyncClient() as client:
        r = await client.get(url_serial, headers=headers, params=params_serial)
        if r.status_code != 200:
            print(f"Serial API Error: {r.status_code}")
            return
            
        entry = r.json().get('serial-metadata-response', {}).get('entry', [])[0]
        
        current_y = datetime.now().year
        start_y_raw = entry.get('coverageStartYear')
        end_y_raw = entry.get('coverageEndYear')
        source_status = entry.get('source-status')
        agg_type = str(entry.get('prism:aggregationType', '')).lower()
        
        try: target_end = int(end_y_raw) if end_y_raw else current_y
        except: target_end = current_y
            
        is_active = source_status == 'Active'
        is_book_series = agg_type in ['book series', 'bookseries']
        
        if (is_active or is_book_series) and target_end < current_y:
            print(f"DEBUG: Extending search end to {current_y} for Active/BookSeries source")
            target_end = current_y
            
        try: target_start = max(int(start_y_raw), target_end - 50) if start_y_raw else target_end - 5
        except: target_start = target_end - 5

        gap_tolerance = 10 if is_book_series else 5
        search_cutoff = max(target_start - 5, target_end - 50)
        
        print(f"Target Range: {target_end} down to {search_cutoff}")
        
        # We won't actually fetch all years to save quota, but let's check the loop range
        print(f"Loop will run for years: {list(range(target_end, search_cutoff - 1, -1))}")
        
        # Check actual counts for a few years to see if there's data outside 2013-2014
        test_years = [2018, 2015, 2014, 2013, 2012]
        for y in test_years:
            url_search = "https://api.elsevier.com/content/search/scopus"
            params_search = {"query": f"ISSN({issn}) AND PUBYEAR IS {y}", "count": 0}
            r_s = await client.get(url_search, headers=headers, params=params_search)
            if r_s.status_code == 200:
                total = r_s.json().get('search-results', {}).get('opensearch:totalResults', '0')
                print(f"Year {y}: {total} docs")
            else:
                print(f"Year {y} Fetch Error: {r_s.status_code}")

if __name__ == '__main__':
    asyncio.run(simulate_phase26_recovery("2051-2317"))
