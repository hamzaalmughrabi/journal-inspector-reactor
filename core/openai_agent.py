import os
import json
import time
from openai import OpenAI
from dashboard_aggregator import get_dashboard_metrics

# Initialize the OpenAI client
# Ensure you have set your OPENAI_API_KEY environment variable:
# Windows: set OPENAI_API_KEY=your-api-key-here
# Or pass it explicitly: client = OpenAI(api_key="your-api-key-here")
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def generate_dashboard_insights_openai(metrics_data=None):
    """Feeds aggregate metrics to OpenAI to generate the dashboard narrative."""
    
    if not metrics_data:
        try:
            metrics_data = get_dashboard_metrics()
        except Exception as e:
            print(f"Error fetching metrics (mocking data for now): {e}")
            metrics_data = {"total_publications": 1500, "suspicious_count": 5}
            
    metrics_json = json.dumps(metrics_data, indent=2)
    
    system_prompt = """
You are an expert AI Analytics Agent integrated into the Institutional Research system.
Your task is to generate a structured monthly institutional research dashboard based on the provided metrics.

Dashboard Requirements:
1) Overview Section: Total publications, active journals, status counts.
2) Trends Section: Growth rates, year-over-year trends.
3) Impact Section: Highlight high-impact statistics or placeholders.
4) Executive Summary: Provide 3-5 concise bullet points summarizing risks, anomalies, and overall health.

Output format:
- Structured JSON ONLY.
- Include an 'executive_summary' narrative.
- Include 'alert_flags' if triggered by the data.

Tone:
Professional, analytical, executive-level reporting suitable for university leadership.
"""

    user_prompt = f"""
Current Aggregate Metrics:
{metrics_json}

Please generate the dashboard insights based on these metrics.
"""

    print("Calling OpenAI API for Dashboard Insights...")
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o", # You can change this to gpt-4-turbo or gpt-3.5-turbo
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={ "type": "json_object" }, # Ensures the output is valid JSON
            temperature=0.2,
        )
        
        raw_text = response.choices[0].message.content
        parsed = json.loads(raw_text)
        return parsed
        
    except Exception as e:
        print(f"ERROR calling OpenAI: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    start = time.time()
    result = generate_dashboard_insights_openai()
    print(json.dumps(result, indent=2))
    print(f"Generated in {time.time() - start:.2f}s")
