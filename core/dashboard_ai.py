import json
import requests
import time
from dashboard_aggregator import get_dashboard_metrics

def generate_dashboard_insights(metrics_data=None):
    """Feeds aggregate metrics to the local Qwen model to generate the dashboard narrative."""
    
    if not metrics_data:
        metrics_data = get_dashboard_metrics()
        
    metrics_json = json.dumps(metrics_data, indent=2)
    
    prompt = f"""
You are an AI Analytics Agent integrated into the Nuclear Reactor system.

Your task is to generate a structured monthly institutional research dashboard using Scopus-derived data.

System Context:
- Data source: Scopus API + Local SQLite cache
- Dataset size: ~48,000 journals
- Current Aggregate Metrics:
{metrics_json}

Dashboard Requirements:

1) Overview Section:
- Total publications
- Total citations (Estimate if unavailable)
- Institutional h-index (Estimate if unavailable)
- Total active journals
- Suspicious journals count
- Discontinued journals count

2) Trends Section:
- Publications per year (6-year trend)
- Citations per year (Estimate if unavailable)
- Growth rate %
- Regression slope analysis

3) Impact Section:
- Average citations per document (Estimate if unavailable)
- Top 10 cited papers (Generate placeholder stating "Data pending API fetch")
- High impact journals (Generate placeholder)
- h-index yearly progression (Estimate if unavailable)

4) Research Strengths:
- Publications by subject area (Generate placeholder)
- Fastest growing subject area (Generate placeholder)
- Declining subject area (if any) (Generate placeholder)

5) People:
- Top 10 authors by publications (Generate placeholder)
- Top 10 authors by h-index (Generate placeholder)
- Collaboration index (Generate placeholder)

6) Collaboration:
- National vs International co-authorship % (Generate placeholder)
- Funding sponsor distribution (Generate placeholder)
- University-funded vs external-funded % (Generate placeholder)

AI Responsibilities:
- Generate risk analysis summary based on the provided aggregate metrics.
- Detect anomalies (spikes or collapses in the publications per year).
- Highlight journals transitioning Stable -> Dead (if Data available).
- Provide executive-level insights (3-5 bullet points).
- Generate explanation text suitable for university leadership.

Output format:
- Structured JSON ONLY.
- Separate sections matching the 6 requirements above.
- Include 'executive_summary' narrative paragraph.
- Include 'alert_flags' if triggered.

Tone:
Professional, analytical, executive-level reporting.
"""

    payload = {
        "model": "gemma3:1b",  # Using the user-requested lightweight model
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }
    
    url = "http://localhost:11434/api/generate"
    print("Calling Local AI for Dashboard Insights...")
    
    try:
        response = requests.post(url, json=payload, timeout=300)
        if response.status_code == 200:
            data = response.json()
            raw_text = data.get('response', '{}')
            parsed = json.loads(raw_text)
            return parsed
        else:
            print(f"API Error {response.status_code}: {response.text}")
            return {"error": f"API Error {response.status_code}"}
            
    except Exception as e:
        print(f"ERROR: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    start = time.time()
    result = generate_dashboard_insights()
    print(json.dumps(result, indent=2))
    print(f"Generated in {time.time() - start:.2f}s")
