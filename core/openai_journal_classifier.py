import os
import json
from openai import OpenAI

# Initialize the OpenAI client
# Ensure OPENAI_API_KEY environment variable is set
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def classify_journal_risk(journal_data):
    """
    Sends journal data to OpenAI to classify its risk level.
    """
    system_prompt = """
You are an expert AI Research Integrity Analyst. Your job is to interpret complex journal metrics and provide a professional risk report for authors.
 
You will receive metrics (growth, volatility, explosion_score, volume_shock, age, hybrid_risk).
 
Follow this format strictly for the 'reasoning' field:
 
Risk Level: [STABLE/LOW RISK | WARNING/MEDIUM RISK | SUSPICIOUS/HIGH RISK] ([Hybrid Probability]%)
Estimated Survival: [Stable / Unpredictable / 3-6 Months / 6-12 Months]

Primary signals detected:
• [Signal 1 with specific metric, e.g. Volume Shock(6.5)]
• [Signal 2]
...

Recommendation for Authors:
[A professional paragraph advising the author whether it is safe to submit their research to this journal.]
 
Classification Mapping (use the 'classification' field):
- "Stable" (Hybrid Risk < 40%)
- "Warning" (Hybrid Risk 40-70%)
- "Suspicious" (Hybrid Risk > 70%)
 
Output Format (strictly JSON exactly matching this schema):
{
  "classification": "Suspicious",
  "reasoning": "Risk Level: HIGH (82%)\nEstimated Survival: 3-6 Months\n\nPrimary signals detected:\n• Volume Shock(5.2) detected in last 3 years\n• Short Lifetime(3 yrs) with massive growth\n\nRecommendation for Authors:\nThis journal shows clear indicators of a 'Greed Phase'. We strongly recommend avoiding submission as the journal is at high risk of being de-indexed by Scopus in the coming months."
}
"""

    user_prompt = f"""
Please analyze the following calculated journal metrics:
{json.dumps(journal_data, indent=2)}
"""

    print(f"Analyzing journal: {journal_data.get('journal_title', 'Unknown')}")
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Using the model specified in your Agent Builder
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={ "type": "json_object" },
            temperature=1.0, # Using the temperature from your Agent Builder
        )
        
        raw_text = response.choices[0].message.content
        parsed = json.loads(raw_text)
        return parsed
        
    except Exception as e:
        print(f"ERROR calling OpenAI: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    # Example usage with mock data
    sample_journal = {
      "journal_title": "International Journal of Example Science",
      "issn": "1234-5678",
      "annual_publications": {
        "2019": 45,
        "2020": 52,
        "2021": 60,
        "2022": 58,
        "2023": 850,
        "2024": 1200
      },
      "current_known_status": "Active"
    }
    
    result = classify_journal_risk(sample_journal)
    print(json.dumps(result, indent=2))
