import sqlite3
import json
import statistics

def find_case_studies():
    conn = sqlite3.connect('scopus_cache.db')
    cursor = conn.cursor()
    
    # We want to find examples for:
    # 1. High Growth
    # 2. Acceleration
    # 3. Citation Lag
    # 4. Low CPP
    # 5. Volatility
    
    cursor.execute("SELECT issn, display_name, yearly_data FROM journal_cache LIMIT 500")
    journals = cursor.fetchall()
    
    results = {
        "Growth": None,
        "Acceleration": None,
        "Shock": None,
        "Stable": None,
        "Small_Spike": None
    }
    
    for issn, name, data_json in journals:
        if not data_json or name == 'Unknown': continue
        try:
            data = json.loads(data_json)
            vols = [d['count'] for d in data]
            years = [d['year'] for d in data]
            if len(vols) < 3: continue
            
            # Growth example
            growth = (vols[-1] - vols[-2]) / vols[-2] if vols[-2] > 0 else 0
            if growth > 3.0 and not results["Growth"]:
                results["Growth"] = (issn, name, vols)
                
            # Shock example
            shock = max(vols[-3:]) / min(vols[-3:]) if min(vols[-3:]) > 0 else 0
            if shock > 5.0 and not results["Shock"]:
                results["Shock"] = (issn, name, vols)
                
            # Stable example
            if max(vols) < 100 and max(vols)/min(vols) < 1.5 and len(vols) > 5 and not results["Stable"]:
                results["Stable"] = (issn, name, vols)
                
            # Acceleration
            if len(vols) >= 3:
                g1 = (vols[-1] - vols[-2]) / vols[-2] if vols[-2] > 0 else 0
                g2 = (vols[-2] - vols[-3]) / vols[-3] if vols[-3] > 0 else 0
                accel = g1 - g2
                if accel > 2.0 and not results["Acceleration"]:
                    results["Acceleration"] = (issn, name, vols)

        except: continue
        
    for k, v in results.items():
        if v:
            print(f"{k}: ISSN {v[0]} | {v[1]} | Data: {v[2]}")
            
    conn.close()

if __name__ == '__main__':
    find_case_studies()
