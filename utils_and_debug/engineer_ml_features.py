import json
import pandas as pd
from ml_utils import get_engineered_features, FEATURES

INPUT_FILE = "ml_historical_data.json"
OUTPUT_FILE = "ml_feature_set.csv"

def engineer_features():
    print(f"Loading raw data from {INPUT_FILE}...")
    try:
        with open(INPUT_FILE, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("Error: Input file not found. Process Phase 2 first.")
        return

    all_rows = []
    print(f"Processing {len(data)} journals...")

    for journal in data:
        counts_list = sorted(journal.get('yearly_counts', []), key=lambda x: x['year'])
        if len(counts_list) < 3: continue
        
        volumes = [c['count'] for c in counts_list]
        years = [c['year'] for c in counts_list]
        
        # Calculate features using shared utility
        for i in range(2, len(volumes)):
            features_dict = get_engineered_features(volumes, i)
            if not features_dict: continue
            
            # Label Logic
            label = 0
            if journal['label'] == 1:
                if years[i] >= journal['target_year'] - 1:
                    label = 1
            
            row = {
                "issn": journal['issn'],
                "year": years[i],
                **features_dict,
                "label": label
            }
            all_rows.append(row)

    feature_df = pd.DataFrame(all_rows)
    # Ensure correct column order
    cols = ['issn', 'year'] + FEATURES + ['label']
    feature_df = feature_df[cols]
    feature_df.to_csv(OUTPUT_FILE, index=False)
    print(f"Feature set saved to {OUTPUT_FILE} with {len(feature_df)} samples.")

    feature_df = pd.DataFrame(all_rows)
    feature_df.to_csv(OUTPUT_FILE, index=False)
    print(f"Feature set saved to {OUTPUT_FILE} with {len(feature_df)} samples.")

if __name__ == "__main__":
    engineer_features()
