import requests
import json
import time

def test_local_ai():
    url = "http://localhost:11434/api/generate"
    
    prompt = """
    You are an AI analyst evaluating academic journals for suspicious or predatory behavior.
    Analyze the following publication volume data for a journal over time.
    History:
    2018: 45 publications
    2019: 50 publications
    2020: 55 publications
    2021: 60 publications
    2022: 65 publications
    2023: 1500 publications
    2024: 0 publications
    2025: 0 publications
    
    Does this look like a sudden, massive spike followed by a drop-off, which is highly suspicious?
    
    You MUST output ONLY a raw JSON object with exactly these three keys:
    {
      "ai_status": "Suspicious",
      "ai_probability": 0.95,
      "ai_explanation": "A short explanation of your reasoning."
    }
    """
    
    payload = {
        "model": "qwen2.5:14b",
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.1
        }
    }
    
    print(f"Sending test request to {url} using model qwen2.5:14b... (Timeout=300s)")
    start = time.time()
    
    try:
        response = requests.post(url, json=payload, timeout=300) 
        elapsed = time.time() - start
        
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print(f"Success! Response received in {elapsed:.2f} seconds.")
            data = response.json()
            
            print("\n--- Raw AI Response ---")
            raw_text = data.get('response', 'No response text')
            print(raw_text)
            
            try:
                parsed_json = json.loads(raw_text)
                print("\n--- Parsed JSON Validity ---")
                print(json.dumps(parsed_json, indent=2))
                return True
            except json.JSONDecodeError:
                print("\nERROR: Model did not return valid JSON.")
                return False
                
        else:
            print(f"\nAPI Error {response.status_code}: {response.text}")
            return False
            
    except Exception as e:
        print(f"\nERROR: {e}")
        return False

if __name__ == "__main__":
    test_local_ai()
