import asyncio
import os
import joblib
from ml_utils import get_engineered_features, prepare_feature_vector
from datetime import datetime

# Mocking the math engine logic since we want to test analyze_fraud_pattern in isolation
# but in our case, analyze_fraud_pattern is in app.py. 
# We'll just import it and provide a mock dataset.

import sys
sys.path.append(os.getcwd())
from app import analyze_fraud_pattern

async def verify_hybrid_logic():
    print("Testing Hybrid Risk Detection...")
    
    # Simulate a journal with a massive publication spike in the last year
    # Year: count
    counts = [
        {"year": 2020, "count": 50},
        {"year": 2021, "count": 55},
        {"year": 2022, "count": 60},
        {"year": 2023, "count": 500}, # MASSIVE SPIKE
    ]
    
    status, count, details = analyze_fraud_pattern(counts)
    
    print(f"\nResults for Suspicious Spike Journal:")
    print(f"Status: {status}")
    print(f"Details: {details['ai_explanation']}")
    print(f"AI Probability: {details['ai_probability']}")
    
    # Simulate a Stable journal
    stable_counts = [
        {"year": 2020, "count": 100},
        {"year": 2021, "count": 105},
        {"year": 2022, "count": 98},
        {"year": 2023, "count": 102},
    ]
    
    status_s, count_s, details_s = analyze_fraud_pattern(stable_counts)
    print(f"\nResults for Stable Journal:")
    print(f"Status: {status_s}")
    print(f"Details: {details_s['ai_explanation']}")
    print(f"AI Probability: {details_s['ai_probability']}")

if __name__ == "__main__":
    asyncio.run(verify_hybrid_logic())
