import joblib
import pandas as pd
import numpy as np
import os
from ml_utils import FEATURES

def test_prediction():
    MODEL_PATH = "journal_risk_model.joblib"
    if not os.path.exists(MODEL_PATH):
        print("Model not found")
        return
        
    model = joblib.load(MODEL_PATH)
    
    # Simulate a feature dictionary
    features_dict = {f: 0.1 for f in FEATURES}
    
    # This was the old way (triggers warning)
    # feature_vector = [[features_dict[f] for f in FEATURES]]
    # print("Testing with vector (Expect warning):")
    # model.predict_proba(feature_vector)
    
    # This is the new way
    print("Testing with DataFrame (Expect no warning):")
    feature_row = [features_dict.get(f, 0) for f in FEATURES]
    feature_df = pd.DataFrame([feature_row], columns=FEATURES)
    prob = model.predict_proba(feature_df)
    print(f"Probability: {prob[0][1]}")

if __name__ == '__main__':
    test_prediction()
