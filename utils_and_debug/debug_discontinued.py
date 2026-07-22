import requests
import json
import os

def load_keys():
    keys = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    keys.append(line)
    return keys

def load_inst_token():
    if os.path.exists("inst_token.txt"):
        with open("inst_token.txt", "r") as f:
            return f.read().strip()
    return None

keys = load_keys()
api_key = keys[0] if keys else "YOUR_API_KEY"
inst_token = load_inst_token()

issn = "0096-6711" 
base_url = f"https://api.elsevier.com/content/serial/title/issn/{issn}"
headers = {"X-ELS-APIKey": api_key, "httpAccept": "application/json"}
if inst_token:
    headers["X-ELS-Insttoken"] = inst_token

print(f"--- Fetching for {issn} ---")
r = requests.get(base_url, headers=headers, params={"view": "ENHANCED"})
if r.status_code == 200:
    data = r.json()
    entry = data.get('serial-metadata-response', {}).get('entry', [{}])[0]
    
    # Target fields for discontinued
    title = entry.get('dc:title')
    status = entry.get('source-status')
    coverage = entry.get('coverage-start-year'), entry.get('coverage-end-year')
    history = entry.get('history') # Sometimes shows "continued-as"
    
    print(f"Title: {title}")
    print(f"Status Field: {status}")
    print(f"Coverage: {coverage}")
    print(f"Full Entry Metadata:")
    print(json.dumps(entry, indent=2))
else:
    print(f"Error {r.status_code}: {r.text}")
