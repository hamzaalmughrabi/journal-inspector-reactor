import asyncio
import os
import sys

# Mock the environment to load app functions
sys.path.append(os.getcwd())
from app import analyze_fraud_pattern

def verify_leniency():
    print("Testing Famous Publisher Whitelist...")
    
    # Highly suspicious spike (would normally be red)
    counts = [
        {"year": 2020, "count": 100},
        {"year": 2021, "count": 1000}, # 10x Spike
    ]
    
    # Test 1: Ordinary Publisher (Should be Suspicious)
    payload_normal = {
        "journal_title": "Local Small Journal",
        "publisher": "Unknown Publishing House"
    }
    status_n, count_n, details_n = analyze_fraud_pattern(counts, journal_data=payload_normal)
    print(f"\n[Normal Publisher] Status: {status_n}")
    print(f"Explanation: {details_n['ai_explanation'][:100]}...")
    
    # Test 2: Famous Publisher (Should be Warning)
    payload_famous = {
        "journal_title": "Grand Medical Journal",
        "publisher": "Elsevier Science B.V."
    }
    status_f, count_f, details_f = analyze_fraud_pattern(counts, journal_data=payload_famous)
    print(f"\n[Famous Publisher] Status: {status_f}")
    print(f"Explanation: {details_f['ai_explanation'][:100]}...")

    if status_n == "Suspicious" and status_f == "Warning":
        print("\nSUCCESS: Leniency logic verified. Famous publisher spike downgraded to Warning.")
    else:
        print("\nFAILURE: Logic mismatch.")

if __name__ == "__main__":
    verify_leniency()
