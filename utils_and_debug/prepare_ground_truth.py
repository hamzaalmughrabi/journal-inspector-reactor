import pandas as pd
import re
import random

file_path = "ext_list_Jan_2026.xlsx"
output_file = "ml_ground_truth.csv"

def extract_year(coverage_str):
    if not isinstance(coverage_str, str): return None
    # Find all 4-digit years
    years = re.findall(r'\d{4}', coverage_str)
    if not years: return None
    if 'ongoing' in coverage_str.lower():
        return 2026
    return int(years[-1]) # Return the last year mentioned

def prepare_ground_truth():
    print(f"Loading {file_path}...")
    df = pd.read_excel(file_path, sheet_name=0)
    
    # Identify Positives (Discontinued)
    status_col = df.columns[4]
    discont_col = df.columns[6]
    coverage_col = df.columns[5]
    issn_col = df.columns[2]
    eissn_col = df.columns[3]
    title_col = df.columns[1]
    publisher_col = df.columns[8] # Main Publisher
    
    print("Filtering discontinued journals...")
    pos_mask = (df[status_col].astype(str).str.contains('Inactive', case=False)) & \
               (df[discont_col].astype(str).str.contains('Discontinued', case=False))
    
    positives = df[pos_mask].copy()
    positives['label'] = 1
    positives['target_year'] = positives[coverage_col].apply(extract_year)
    
    # Filter for reasonably recent ones (e.g. 2010+)
    positives = positives[positives['target_year'] >= 2010]
    print(f"Found {len(positives)} recent discontinued journals.")
    
    # Identify Negatives (Stable)
    print("Sampling stable journals...")
    # Stable: Active, and coverage ending in 2025 or 2026
    def is_active_stable(row):
        cov = str(row[coverage_col])
        status = str(row[status_col])
        if 'Active' not in status: return False
        
        years = re.findall(r'\d{4}', cov)
        if not years: return False
        
        start_year = int(years[0])
        end_year = int(years[-1])
        
        # Criteria: Starts 2015 or earlier, and ends 2025/2026
        if start_year <= 2015 and end_year >= 2025:
            return True
        return False
    
    negatives = df[df.apply(is_active_stable, axis=1)].copy()
    negatives['label'] = 0
    negatives['target_year'] = 2026
    
    print(f"Total potential stable journals: {len(negatives)}")
    
    # Balance the dataset (e.g., 2 negs for 1 pos, or 1:1)
    sample_size = min(len(negatives), len(positives) * 2)
    negatives_sample = negatives.sample(n=sample_size, random_state=42)
    
    # Combine
    combined = pd.concat([positives, negatives_sample])
    
    # Cleanup and normalize ISSN
    def normalize_issn(x):
        if not isinstance(x, str): return None
        return x.replace('-', '').strip()
        
    combined['clean_issn'] = combined[issn_col].apply(normalize_issn)
    combined['clean_eissn'] = combined[eissn_col].apply(normalize_issn)
    
    # Final output columns
    final_df = combined[[title_col, 'clean_issn', 'clean_eissn', 'label', 'target_year', status_col, coverage_col, publisher_col]]
    final_df.columns = ['title', 'issn', 'eissn', 'label', 'target_year', 'source_status', 'coverage_string', 'publisher']
    
    final_df.to_csv(output_file, index=False)
    print(f"Final GT Dataset saved to {output_file} with {len(final_df)} records.")

if __name__ == "__main__":
    prepare_ground_truth()
