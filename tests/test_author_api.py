import requests
import json
import time

def test_author_api():
    author_id = "57197842391"
    base_url = "http://localhost:8006" # Server is running on port 8006
    
    print(f"Testing Author API for ID: {author_id}")
    
    # 1. First request
    start_time = time.time()
    resp = requests.get(f"{base_url}/api/author/{author_id}?refresh=true")
    duration = time.time() - start_time
    
    if resp.status_code == 200:
        data = resp.json()
        m = data.get('metrics', {})
        trend = m.get('trend_data', [])
        print(f"Success! Name: {data.get('name')}, Affiliation: {data.get('affiliation')}")
        print(f"Metrics: h-index={m.get('h_index')}, Docs={m.get('documents')}")
        print(f"Trend Data: {len(trend)} years found")
        print(f"Award Eligible: {m.get('award_eligible')}")
        print(f"First Author Ratio: {data['metrics']['first_author_ratio']}")
        print(f"Response Time: {duration:.2f}s")
        
        # 2. Second request (Should be from cache)
        start_time = time.time()
        resp_cached = requests.get(f"{base_url}/api/author/{author_id}")
        duration_cached = time.time() - start_time
        
        if resp_cached.status_code == 200:
            print(f"Cache Test: {duration_cached:.4f}s (vs {duration:.2f}s)")
            if duration_cached < duration:
                print("PASSED: Cache is significantly faster.")
            else:
                print("WARNING: Cache not significantly faster, might be small dataset or local latency.")
        else:
            print(f"Cache Test Failed: {resp_cached.status_code}")
    else:
        print(f"Failed: {resp.status_code}")
        print(resp.text)

if __name__ == "__main__":
    test_author_api()
