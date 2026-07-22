import asyncio
import os
import sys

# Mock the environment to load app functions
sys.path.append(os.getcwd())
from app import analyze_fraud_pattern

def verify_hybrid():
    print("Testing Refined Hybrid Risk Engine (40% Math / 60% ML)...")
    
    # CASE 1: High Risk (70%+)
    counts_high = [
        {"year": 2020, "count": 100},
        {"year": 2021, "count": 800}, # Major Spike
    ]
    print("\n[CASE 1: High Risk Prediction]")
    status, count, details = analyze_fraud_pattern(counts_high, journal_data={"journal_title": "Suspicious Science"})
    print(f"Status: {status}")
    print(f"Hybrid Score Details: {details['reason']}")
    print(f"AI Explanation Snippet:\n{details['ai_explanation'][:200]}...")

    # CASE 2: Medium Risk (40-70%)
    counts_med = [
        {"year": 2020, "count": 100},
        {"year": 2021, "count": 250}, # Moderate Spike
    ]
    print("\n[CASE 2: Medium Risk Prediction]")
    status_m, count_m, details_m = analyze_fraud_pattern(counts_med, journal_data={"journal_title": "Warning Weekly"})
    print(f"Status: {status_m}")
    print(f"Hybrid Score Details: {details_m['reason']}")
    
    # CASE 3: Low Risk (<40%)
    counts_low = [
        {"year": 2020, "count": 100},
        {"year": 2021, "count": 110}, # Stable
    ]
    print("\n[CASE 3: Low Risk Prediction]")
    status_l, count_l, details_l = analyze_fraud_pattern(counts_low, journal_data={"journal_title": "Stable Studies"})
    print(f"Status: {status_l}")
    print(f"Hybrid Score Details: {details_l['reason']}")

    # CASE 4: Famous Publisher Damping
    print("\n[CASE 4: Famous Publisher Damping]")
    status_f, count_f, details_f = analyze_fraud_pattern(counts_high, journal_data={"journal_title": "Elsevier Quality", "publisher": "Elsevier"})
    print(f"Status: {status_f}")
    print(f"Hybrid Score Details: {details_f['reason']}")
    print(f"AI Explanation Snippet: {details_f['ai_explanation'][:100]}...")

    print("\n--- Logic Verification ---")
    if "Hybrid Risk" in details['reason']:
        print("SUCCESS: Hybrid weighting and label mapping logic initialized.")
    else:
        print("FAILURE: Risk mapping mismatch.")

if __name__ == "__main__":
    verify_hybrid()
