import numpy as np
import sys
import os

# Mock the environment to load app functions
sys.path.append(os.getcwd())
from app import calculate_advanced_risk, analyze_fraud_pattern, ml_model

def debug_arabian():
    # Estimating data from the screenshot
    counts = [
        {"year": 2008, "count": 10},
        {"year": 2009, "count": 20},
        {"year": 2010, "count": 40},
        {"year": 2011, "count": 120},
        {"year": 2012, "count": 100},
        {"year": 2013, "count": 440},
        {"year": 2014, "count": 420},
        {"year": 2015, "count": 850},
        {"year": 2016, "count": 750},
        {"year": 2017, "count": 550},
        {"year": 2018, "count": 800},
        {"year": 2019, "count": 800},
        {"year": 2020, "count": 1300},
        {"year": 2021, "count": 2250},
    ]
    
    print("--- Running calculate_advanced_risk ---")
    risk_score, metrics = calculate_advanced_risk(counts)
    print(f"Risk Score: {risk_score}")
    print(f"Metrics: {metrics}")
    
    print("\n--- Running analyze_fraud_pattern ---")
    status, count, details = analyze_fraud_pattern(counts)
    print(f"Final Status: {status}")
    print(f"Probability: {details['ai_probability']}")
    print(f"Explanation: {details['ai_explanation']}")
    print(f"Hybrid Score Details: {details['reason']}")

if __name__ == "__main__":
    debug_arabian()
