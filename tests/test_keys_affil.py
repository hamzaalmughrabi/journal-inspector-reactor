import requests
import os

def load_keys():
    keys = []
    if os.path.exists("keys.txt"):
        with open("keys.txt", "r") as f:
            for line in f:
                k = line.strip()
                if k and not k.startswith("#"):
                    keys.append(k)
    return keys

keys = load_keys()
HARVARD_ID = "60020353"

for api_key in keys:
    url = f"https://api.elsevier.com/content/affiliation/affiliation_id/{HARVARD_ID}"
    headers = {
        "X-ELS-APIKey": api_key,
        "httpAccept": "application/json"
    }
    
    print(f"Trying key: {api_key[:8]}...")
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        print(f"SUCCESS! Key {api_key[:8]} has Affiliation access.")
        data = response.json()
        print(json.dumps(data, indent=2))
        exit(0)
    else:
        print(f"Error {response.status_code}")

print("None of the keys have Affiliation access.")
