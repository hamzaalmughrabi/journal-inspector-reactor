import pandas as pd
import asyncio
import httpx
import os
import time
import json
import re
import csv
from datetime import datetime

# Reusing parts of app.py logic for consistency
DB_PATH = "ml_historical_data.json"
KEYS_FILE = "keys.txt"
INST_TOKEN_FILE = "inst_token.txt"

class AsyncKeyManager:
    def __init__(self, keys_file, inst_token_file):
        self.keys = []
        self.inst_token = None
        self.stats = {}
        self._load_config(keys_file, inst_token_file)
        self.lock = asyncio.Lock()

    def _load_config(self, keys_file, inst_token_file):
        if os.path.exists(keys_file):
            with open(keys_file, "r") as f:
                for line in f:
                    k = line.strip()
                    if k and not k.startswith("#"):
                        self.keys.append(k)
                        self.stats[k] = {"remaining": 5000, "latency": 0, "fail_count": 0, "last_429": 0}
        
        if os.path.exists(inst_token_file):
            with open(inst_token_file, "r") as f:
                for line in f:
                    token = line.strip()
                    if token and not token.startswith("#") and "YOUR_INSTITUTION" not in token:
                        self.inst_token = token
                        break

    async def get_best_key(self):
        async with self.lock:
            now = time.time()
            available_keys = [k for k in self.keys if now - self.stats[k]['last_429'] > 10]
            if not available_keys: return None
            return sorted(available_keys, key=lambda k: (-self.stats[k]['remaining'], self.stats[k]['latency']))[0]

    async def update_stats(self, key, remaining=None, latency=None, is_429=False):
        async with self.lock:
            if remaining is not None: self.stats[key]['remaining'] = int(remaining)
            if latency is not None: self.stats[key]['latency'] = (self.stats[key]['latency'] * 0.7) + (latency * 0.3)
            if is_429: 
                self.stats[key]['last_429'] = time.time()
                self.stats[key]['remaining'] = 0

akm = AsyncKeyManager(KEYS_FILE, INST_TOKEN_FILE)

async def async_get_with_retry(client, url, headers, params, api_key):
    for attempt in range(3):
        start_time = time.time()
        try:
            r = await client.get(url, headers=headers, params=params, timeout=15)
            latency = time.time() - start_time
            remaining = r.headers.get("X-RateLimit-Remaining")
            await akm.update_stats(api_key, remaining=remaining, latency=latency)

            if r.status_code == 200:
                return r
            elif r.status_code == 429:
                await akm.update_stats(api_key, is_429=True)
                await asyncio.sleep(2 ** attempt)
            else:
                await asyncio.sleep(1)
        except Exception as e:
            await asyncio.sleep(1)
    return None

async def fetch_year_count(client, issn, year):
    api_key = await akm.get_best_key()
    if not api_key: 
        await asyncio.sleep(5)
        return await fetch_year_count(client, issn, year)

    url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
    if akm.inst_token: headers["X-ELS-Insttoken"] = akm.inst_token
    
    query = f"ISSN({issn}) AND PUBYEAR IS {year}"
    params = {"query": query, "count": 0}
    
    r = await async_get_with_retry(client, url, headers, params, api_key)
    if r:
        try:
            return int(r.json().get('search-results', {}).get('opensearch:totalResults', 0))
        except: pass
    return None

async def process_journal(client, row, results_list, pbar_lock, stats):
    issn = row['issn'] if pd.notna(row['issn']) else row['eissn']
    if not issn: return
    
    # Parse Start Year from coverage_string
    years = re.findall(r'\d{4}', str(row['coverage_string']))
    start_year = int(years[0]) if years else 2010
    end_year = int(row['target_year']) if pd.notna(row['target_year']) else 2026
    
    # Limit max history to 20 years to avoid infinite loops on old journals
    start_year = max(start_year, end_year - 20)
    
    journal_data = {
        "title": row['title'],
        "issn": issn,
        "label": row['label'],
        "target_year": end_year,
        "yearly_counts": []
    }
    
    tasks = []
    for year in range(start_year, end_year + 1):
        tasks.append(fetch_year_count(client, issn, year))
    
    counts = await asyncio.gather(*tasks)
    
    for i, year in enumerate(range(start_year, end_year + 1)):
        count = counts[i]
        if count is not None:
            journal_data["yearly_counts"].append({"year": year, "count": count})
    
    results_list.append(journal_data)
    
    async with pbar_lock:
        stats['count'] += 1
        if stats['count'] % 10 == 0:
            print(f"Progress: {stats['count']} / {stats['total']} | Last: {issn}")

async def main():
    if not os.path.exists("ml_ground_truth.csv"):
        print("Error: ml_ground_truth.csv not found.")
        return

    df = pd.read_csv("ml_ground_truth.csv")
    print(f"Processing {len(df)} journals...")
    
    results = []
    pbar_lock = asyncio.Lock()
    stats = {'count': 0, 'total': len(df)}
    
    async with httpx.AsyncClient() as client:
        # Process in chunks of 50 to avoid over-concurrency
        chunk_size = 50
        for i in range(0, len(df), chunk_size):
            chunk = df.iloc[i : i + chunk_size]
            tasks = [process_journal(client, row, results, pbar_lock, stats) for _, row in chunk.iterrows()]
            await asyncio.gather(*tasks)
            
            # Save periodic progress
            with open(DB_PATH, "w") as f:
                json.dump(results, f, indent=2)
            
    print(f"Finished! Total journals processed: {len(results)}")
    print(f"Data saved to {DB_PATH}")

if __name__ == "__main__":
    asyncio.run(main())
