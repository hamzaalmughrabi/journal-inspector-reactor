import requests
import json

def verify_final_trend():
    author_id = "57197842391"
    url = f"http://localhost:8006/api/author/{author_id}?refresh=true"
    
    resp = requests.get(url)
    if resp.status_code == 200:
        data = resp.json()
        trend = data.get('metrics', {}).get('trend_data', [])
        print("Final Trend Data for Sabri:")
        for entry in trend:
            print(f"  Year {entry['year']}: Docs={entry['documents']}, Cites={entry['citations']}")
    else:
        print(f"Failed: {resp.status_code}")

if __name__ == "__main__":
    verify_final_trend()
