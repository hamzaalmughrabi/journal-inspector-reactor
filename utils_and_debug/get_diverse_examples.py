import sqlite3
import json

def get_diverse_examples():
    conn = sqlite3.connect('scopus_cache.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT issn, display_name, yearly_data, publisher FROM journal_cache LIMIT 2000")
    journals = cursor.fetchall()
    
    results = []
    
    for row in journals:
        issn, name, data_json, publisher = row
        if not data_json or name == 'Unknown' or len(name) < 5: continue
        
        try:
            data = json.loads(data_json)
            if len(data) < 3: continue
            
            vols = [d.get('count', 0) for d in data if d.get('count') is not None]
            if not vols: continue
            
            growth = (vols[-1] - vols[-2]) / vols[-2] if len(vols) > 1 and vols[-2] > 0 else 0
            shock = max(vols) / min(vols) if min(vols) > 0 else 0
            
            results.append({
                "issn": issn,
                "name": name,
                "publisher": publisher,
                "growth": growth,
                "shock": shock,
                "max_vol": max(vols),
                "last_vol": vols[-1]
            })
        except: continue
        
    # Pick representative cases
    cases = []
    
    # Growth Cases
    growth_cases = sorted([r for r in results if r['growth'] > 2], key=lambda x: x['growth'], reverse=True)[:5]
    # Stability Cases
    stable_cases = sorted([r for r in results if r['shock'] < 1.2 and r['max_vol'] > 100], key=lambda x: x['max_vol'], reverse=True)[:5]
    # Shock Cases
    shock_cases = sorted([r for r in results if r['shock'] > 10], key=lambda x: x['shock'], reverse=True)[:5]
    
    print("NAME | ISSN | GROWTH | SHOCK | MAX_VOL")
    print("-" * 50)
    for c in growth_cases + stable_cases + shock_cases:
        print(f"{c['name']} | {c['issn']} | {c['growth']:.2f} | {c['shock']:.2f} | {c['max_vol']}")
        
    conn.close()

if __name__ == '__main__':
    get_diverse_examples()
