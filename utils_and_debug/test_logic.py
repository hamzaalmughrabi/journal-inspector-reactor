import sys
import os

# Mocking Flask/FastAPI context if needed, but we just want to test the logic
import app

def test_quota_detection():
    # Test ISSN
    test_issn = "0036-8075" # Science
    print(f"Testing quota detection for {test_issn}...")
    
    # This should return {'error': 'QUOTA_EXCEEDED'} if current key is still over limit
    result = app.get_journal_data_scopus(test_issn)
    print(f"Result: {result}")
    
    if result and result.get('error') == 'QUOTA_EXCEEDED':
        print("✅ SUCCESS: Quota Exceeded correctly detected.")
    else:
        print("❌ FAILURE: Quota Exceeded not detected as expected. Result might be different if quota reset.")

if __name__ == "__main__":
    test_quota_detection()
