import asyncio
import json
import numpy as np
import os
from app import analyze_fraud_pattern, CacheManager

# Mock Data for a "Greedy" predatory journal
mock_journal = {
    'issn': 'TEST-GREED-01',
    'display_name': 'Predatory Journal of Greed',
    'publisher': 'Ghost Publisher Ltd',
    'coverage_start_year': '2022',
    'subject_areas': ['Mathematics'] # Low-volume field
}

# 3-year sequence: Stable 50 -> 100 -> 2000 (Huge Shock)
mock_yearly_data = [
    {"year": 2024, "count": 2000, "citations": 2}, # Latest: 2000 papers, 2 cites (Critical)
    {"year": 2023, "count": 100, "citations": 80},
    {"year": 2022, "count": 50, "citations": 45}
]

async def verify_integrated_shield():
    print("--- 🛡️ VERIFYING AUTHOR SAFETY SHIELD ---")
    
    # Run the risk engine
    status, max_count, health = analyze_fraud_pattern(
        mock_yearly_data, journal_data=mock_journal
    )
    
    print(f"Status: {status}")
    print(f"AI Probability: {health.get('ai_probability') * 100:.1f}%")
    print(f"Author Advice: {health.get('author_advice')}")
    print(f"Confidence: {health.get('confidence_score')}%")
    print("\n--- 🧠 ANALYST EXPLANATION ---")
    print(health.get('ai_explanation'))
    
    # Check for specific flags
    print("\n--- 🚩 SIGNALS DETECTED ---")
    # Note: ai_explanation contains the flags in the current implementation
    if "Volume Shock" in str(health): print("✅ Volume Shock Triggered")
    if "Temporal" in str(health): print("✅ Temporal Pattern Triggered")
    if "Structural Anomaly" in str(health): print("✅ Structural Anomaly Triggered")
    if "Citation Integrity" in str(health): print("✅ Citation Integrity Triggered")

if __name__ == "__main__":
    asyncio.run(verify_integrated_shield())
