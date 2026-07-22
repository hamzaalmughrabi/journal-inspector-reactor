import requests
import json

with open("keys.txt", "r") as f:
    keys = [line.strip() for line in f if line.strip() and not line.startswith("#")]

results = []
url = "https://api.elsevier.com/content/search/scopus"
# Small valid query just to get headers back
params = {"query": "ISSN(00014273) AND PUBYEAR IS 2024", "count": 0}

for key in keys:
    headers = {"X-ELS-APIKey": key, "httpAccept": "application/json"}
    try:
        r = requests.get(url, headers=headers, params=params, timeout=10)
        remaining = r.headers.get("X-RateLimit-Remaining", "N/A")
        reset = r.headers.get("X-RateLimit-Reset", "N/A")
        results.append({
            "key": key[:8] + "...",
            "status_code": r.status_code,
            "quota_remaining": remaining,
            "reset_timestamp": reset
        })
    except Exception as e:
        results.append({"key": key[:8] + "...", "status_code": "Error", "error": str(e)})

print(json.dumps(results, indent=2))
