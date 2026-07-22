import requests
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import re
import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue

# --- System Settings ---

CURRENT_YEAR = datetime.now().year
CURRENT_MONTH = datetime.now().strftime("%Y-%m")
SUSPICIOUS_THRESHOLD_RATIO = 3.0
SUSPICIOUS_ABSOLUTE_COUNT_JOURNAL = 1000

# File Paths
KEYS_FILE = "keys.txt"
INST_TOKEN_FILE = "inst_token.txt"
REPORT_FILE = "analysis_report_all.csv"

class KeyManager:
    def __init__(self, keys_file, inst_token_file):
        self.keys = []
        self.inst_token = None
        self.lock = threading.Lock()
        self.key_stats = {} # key: {'remaining': 5000, 'reset': timestamp, 'last_used': 0}
        
        # Load Keys
        if os.path.exists(keys_file):
            with open(keys_file, "r") as f:
                for line in f:
                    k = line.strip()
                    if k and not k.startswith("#"):
                        self.keys.append(k)
                        self.key_stats[k] = {'remaining': 5000, 'reset': 0, 'last_used': 0}
        
        # Load Inst Token
        if os.path.exists(inst_token_file):
            with open(inst_token_file, "r") as f:
                token = f.read().strip()
                if token and "YOUR_INSTITUTION_TOKEN" not in token:
                    self.inst_token = token

    def get_best_key(self):
        with self.lock:
            # Sort by last_used (ascending) and then by remaining (descending)
            # This ensures we rotate through all keys before repeating
            sorted_keys = sorted(self.keys, key=lambda k: (self.key_stats[k]['last_used'], -self.key_stats[k]['remaining']))
            if not sorted_keys:
                return None
            key = sorted_keys[0]
            self.key_stats[key]['last_used'] = time.time()
            return key

    def update_stats(self, key, remaining, reset_time=None):
        with self.lock:
            if key in self.key_stats:
                self.key_stats[key]['remaining'] = int(remaining)
                if reset_time:
                    self.key_stats[key]['reset'] = int(reset_time)

# Initialize Key Manager
km = KeyManager(KEYS_FILE, INST_TOKEN_FILE)

def get_with_retry(url, headers, params, timeout=10):
    """Retries with backoff on 429 (Rate Limit)"""
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=timeout)
            if r.status_code == 429:
                wait_time = (2 ** attempt) + (time.time() % 1) # Exponential backoff + jitter
                time.sleep(wait_time)
                continue
            return r
        except Exception:
            if attempt == 2: raise
            time.sleep(1)
    return None

def extract_issn(text):
    if not isinstance(text, str): return None
    match = re.search(r'\d{4}-[\dX]{4}', text)
    if match: return match.group(0)
    match = re.search(r'\b\d{7}[\dX]\b', text)
    if match:
        found = match.group(0)
        return f"{found[:4]}-{found[4:]}"
    return None

def extract_issns_from_file(filename):
    issns = []
    if filename.lower().endswith('.xlsx'):
        try:
            df = pd.read_excel(filename)
            def clean_numeric_issn(val):
                if pd.isna(val): return None
                s = str(val).split('.')[0]
                if len(s) < 8: s = s.zfill(8)
                return s
            found_any = False
            for col in df.columns:
                if any(target in col.upper() for target in ['ISSN', 'EISSN']):
                    found_any = True
                    col_issns = df[col].apply(clean_numeric_issn).apply(extract_issn)
                    issns.extend(col_issns[col_issns.notnull()].tolist())
            if not found_any:
                for col in df.columns:
                    col_issns = df[col].dropna().astype(str).apply(extract_issn)
                    issns.extend(col_issns[col_issns.notnull()].tolist())
        except Exception as e: print(f"❌ Error: {e}")
    else:
        try:
            with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    issn = extract_issn(line)
                    if issn: issns.append(issn)
        except Exception as e: print(f"❌ Error: {e}")
    return list(dict.fromkeys([i for i in issns if i]))

def get_journal_data_scopus_manual(issn, title, source_id, api_key):
    base_url = "https://api.elsevier.com/content/search/scopus"
    headers = {"X-ELS-APIKey": api_key}
    if km.inst_token: headers["X-ELS-Insttoken"] = km.inst_token
    
    yearly_data = []
    current_year = datetime.now().year 
    for year in range(current_year, current_year - 6, -1):
        query = f'SOURCE-ID({source_id}) AND pubyear is {year} AND NOT doctype(ip)' if source_id else \
                f'EXACTSRCTitle("{title}") AND pubyear is {year} AND NOT doctype(ip)'
        
        r = get_with_retry(base_url, headers, {"query": query, "count": 0, "httpAccept": "application/json"})
        if r and r.status_code == 200:
            km.update_stats(api_key, r.headers.get('X-RateLimit-Remaining', 0))
            total = int(r.json().get('search-results', {}).get('opensearch:totalResults', '0'))
            if total > 0 or year >= current_year - 1:
                yearly_data.append({'year': year, 'works_count': total})
        elif r and r.status_code == 429: # Give up on this journal if still 429 after retries
             break
    return {'display_name': title, 'id': issn, 'counts_by_year': yearly_data, 'view_used': 'SCOPUS_SEARCH_LOOP'}

def get_journal_data_scopus(issn):
    api_key = km.get_best_key()
    if not api_key: return None, "No API keys available"
    
    base_url = f"https://api.elsevier.com/content/serial/title/issn/{issn}"
    headers = {"X-ELS-APIKey": api_key}
    if km.inst_token: headers["X-ELS-Insttoken"] = km.inst_token

    # Small random jitter to prevent synchronized bursts
    time.sleep((hash(issn) % 100) / 1000.0)

    try:
        r_std = get_with_retry(base_url, headers, {"view": "STANDARD", "httpAccept": "application/json"})
        if r_std and r_std.status_code == 200:
            km.update_stats(api_key, r_std.headers.get('X-RateLimit-Remaining', 0))
            data = r_std.json()
            entry = data['serial-metadata-response'].get('entry', [{}])[0]
            title = entry.get('dc:title', 'Unknown Journal')
            source_id = entry.get('source-id')
            
            # Try ENHANCED
            r_enh = get_with_retry(base_url, headers, {"view": "ENHANCED", "httpAccept": "application/json"})
            if r_enh and r_enh.status_code == 200:
                return process_response(r_enh.json(), issn, "ENHANCED"), "Success"
            
            # Fallback to Manual
            return get_journal_data_scopus_manual(issn, title, source_id, api_key), "Success"
        
        status = f"HTTP {r_std.status_code}" if r_std else "Request Failed"
        return None, status
    except Exception as e: return None, str(e)

def process_response(data, issn, view_type):
    entry = data['serial-metadata-response'].get('entry', [{}])[0]
    title = entry.get('dc:title', 'Unknown Journal')
    yearly_data = []
    if view_type == "ENHANCED" and 'yearly-data' in entry:
        infos = entry['yearly-data'].get('info', [])
        if isinstance(infos, dict): infos = [infos]
        for info in infos:
            try: yearly_data.append({'year': int(info.get('year')), 'works_count': int(info.get('publicationCount', 0))})
            except: continue
    return {'display_name': title, 'id': issn, 'counts_by_year': yearly_data, 'view_used': view_type}

def analyze_fraud_pattern(counts_by_year):
    if not counts_by_year: return "No data", 0, 0, 0
    df = pd.DataFrame(counts_by_year).sort_values('year')
    target_year = df.iloc[-1]['year']
    target_count = df.iloc[-1]['works_count']
    prev_years = df[(df['year'] >= target_year - 3) & (df['year'] < target_year)]
    avg_prev = prev_years['works_count'].mean() if not prev_years.empty else 0
    flag = "✅ Normal"
    if avg_prev > 0 and (target_count > avg_prev * SUSPICIOUS_THRESHOLD_RATIO): flag = "🚨 Suspicious: Spike"
    return flag, target_count, avg_prev, target_year

def worker(issn, total, current_index):
    print(f"[{current_index}/{total}] Checking {issn}...")
    data, status = get_journal_data_scopus(issn)
    row_data = {"ISSN": issn, "Journal Name": "Unknown", "Source": "Failed", "Latest Year": "N/A", "Publication Count": "N/A", "Status": status, "CheckMonth": CURRENT_MONTH}
    if data:
        flag, count, avg, year = analyze_fraud_pattern(data.get('counts_by_year', []))
        row_data.update({"Journal Name": data['display_name'].replace(",", " "), "Source": data['view_used'], "Latest Year": year, "Publication Count": count, "Status": flag})
    
    with threading.Lock():
        if not os.path.exists(REPORT_FILE):
            with open(REPORT_FILE, 'w', encoding='utf-8') as f: f.write("ISSN,Journal Name,Source,Latest Year,Publication Count,Status,CheckMonth\n")
        with open(REPORT_FILE, 'a', encoding='utf-8') as f:
            f.write(f"{row_data['ISSN']},{row_data['Journal Name']},{row_data['Source']},{row_data['Latest Year']},{row_data['Publication Count']},{row_data['Status']},{row_data['CheckMonth']}\n")

def process_batch_file(filename):
    issns = extract_issns_from_file(filename)
    if not issns: return
    
    processed_this_month = set()
    if os.path.exists(REPORT_FILE):
        try:
            df = pd.read_csv(REPORT_FILE)
            processed_this_month = set(df[df['CheckMonth'] == CURRENT_MONTH]['ISSN'].astype(str).tolist())
            print(f"🔄 Monthly Check: Found {len(processed_this_month)} journals already checked in {CURRENT_MONTH}. Skipping...")
        except: pass

    to_process = [i for i in issns if i not in processed_this_month]
    if not to_process:
        print("✅ All journals already processed for this month.")
        return

    print(f"🚀 Speed Mode: Processing {len(to_process)} journals with {len(km.keys)} API Keys...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(worker, issn, len(to_process), i): issn for i, issn in enumerate(to_process, 1)}
        for future in as_completed(futures):
            try: future.result()
            except Exception as e: print(f"Error in thread: {e}")

    elapsed = time.time() - start_time
    print(f"\n✅ Done! Processed {len(to_process)} journals in {elapsed/60:.2f} minutes.")

def main_menu():
    print("\n🕵️ Journal Inspector - ULTRA SPEED (Monthly Cycle Enabled)")
    while True:
        choice = input("\nEnter ISSN, 'batch', or 'q': ").strip()
        if choice.lower() == 'q': break
        if choice.lower() == 'batch':
            fname = input("Filename (e.g. journals.txt): ").strip()
            process_batch_file(fname)
            continue
        issn_input = extract_issn(choice)
        if issn_input:
            data, status = get_journal_data_scopus(issn_input)
            if data:
                flag, count, avg, year = analyze_fraud_pattern(data.get('counts_by_year', []))
                print(f"📊 Report: {data['display_name']} -> {flag} ({count} pubs)")
            else: print(f"❌ Error: {status}")
        else: print("❌ Invalid ISSN")

if __name__ == "__main__":
    main_menu()
