import numpy as np
import sys
import os

# Mock the environment to load app functions
sys.path.append(os.getcwd())
from app import calculate_advanced_risk, analyze_fraud_pattern

def debug_journal():
    # Journal of Ethnopharmacology (0378-8741)
    # Estimating from the screenshot
    counts = [
        {"year": 2011, "count": 780},
        {"year": 2012, "count": 680},
        {"year": 2013, "count": 650},
        {"year": 2014, "count": 700},
        {"year": 2015, "count": 720},
        {"year": 2016, "count": 700},
        {"year": 2017, "count": 450},
        {"year": 2018, "count": 520},
        {"year": 2019, "count": 620},
        {"year": 2020, "count": 860},
        {"year": 2021, "count": 1180},
        {"year": 2022, "count": 980},
        {"year": 2023, "count": 1000},
        {"year": 2024, "count": 1660},
        {"year": 2025, "count": 1550},
    ]
    
    # Elsevier is famous
    journal_data = {
        "journal_title": "Journal of Ethnopharmacology",
        "publisher": "Elsevier B.V."
    }
    
    print("--- Running calculate_advanced_risk ---")
    risk_score, metrics = calculate_advanced_risk(counts)
    print(f"Risk Score: {risk_score}")
    print(f"Metrics: {metrics}")
    
    print("\n--- Running analyze_fraud_pattern ---")
    status, count, details = analyze_fraud_pattern(counts, journal_data=journal_data)
    print(f"Final Status: {status}")
    print(f"Probability: {details['ai_probability']}")
    print(f"Explanation: {details['ai_explanation']}")
    print(f"Hybrid Score Details: {details['reason']}")

if __name__ == "__main__":
    debug_journal()
