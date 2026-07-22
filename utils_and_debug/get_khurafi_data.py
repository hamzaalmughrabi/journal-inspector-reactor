import sqlite3
import json

def get_khurafi_examples():
    conn = sqlite3.connect('scopus_cache.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT issn, display_name, yearly_data, publisher FROM journal_cache LIMIT 1000")
    journals = cursor.fetchall()
    
    examples = []
    seen_issns = set()
    
    for row in journals:
        issn, name, data_json, publisher = row
        if not data_json or name == 'Unknown' or issn in seen_issns: continue
        
        try:
            data = json.loads(data_json)
            if len(data) < 3: continue
            
            vols = [d.get('count', 0) for d in data]
            years = [d.get('year', 0) for d in data]
            
            # Simple metrics for categorization
            growth = (vols[-1] - vols[-2]) / vols[-2] if vols[-2] > 0 else 0
            shock = max(vols[-3:]) / min(vols[-3:]) if min(vols[-3:]) > 0 else 0
            
            examples.append({
                "issn": issn,
                "name": name,
                "publisher": publisher,
                "data": list(zip(years, vols)),
                "growth": growth,
                "shock": shock,
                "max_vol": max(vols)
            })
            seen_issns.add(issn)
            
        except: continue
        
    # Sort and pick the most "Khufari" ones
    # 1. Extreme Growth
    extreme_growth = sorted(examples, key=lambda x: x['growth'], reverse=True)[:5]
    # 2. High Shock
    high_shock = sorted(examples, key=lambda x: x['shock'], reverse=True)[:5]
    # 3. High Volume Stable
    hv_stable = sorted([e for e in examples if e['shock'] < 1.5 and e['max_vol'] > 1000], key=lambda x: x['max_vol'], reverse=True)[:5]
    
    print("--- EXTREME GROWTH ---")
    for e in extreme_growth: print(f"{e['issn']} | {e['name']} | G:{e['growth']:.2f} | {e['data']}")
    
    print("\n--- HIGH SHOCK ---")
    for e in high_shock: print(f"{e['issn']} | {e['name']} | S:{e['shock']:.2f} | {e['data']}")
    
    print("\n--- HIGH VOLUME STABLE ---")
    for e in hv_stable: print(f"{e['issn']} | {e['name']} | Max:{e['max_vol']} | {e['data']}")
    
    conn.close()

if __name__ == '__main__':
    get_khurafi_examples()
