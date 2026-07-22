import numpy as np
from sklearn.linear_model import LinearRegression

def calculate_advanced_risk(counts, metadata=None):
    """
    Test function for the advanced mathematical journal risk model based on 10 Metrics.
    counts: list of dicts [{'year': 2020, 'count': 50, 'citations': 20, 'special_issues': 5}, ...]
    metadata: dict {'publisher_removed_journals': 4}
    """
    if not counts or len(counts) < 2:
        return 0, {}  # Need at least 2 years for trend analysis
        
    sorted_counts = sorted(counts, key=lambda x: x['year'])
    years = np.array([c['year'] for c in sorted_counts]).reshape(-1, 1)
    pubs = np.array([c['count'] for c in sorted_counts])
    
    # Metric 6: Indexing Lifetime
    lifetime = years[-1][0] - years[0][0] + 1
    
    mean_pubs = np.mean(pubs)
    std_pubs = np.std(pubs)
    median_pubs = np.median(pubs)
    max_pubs = np.max(pubs)
    
    if mean_pubs == 0:
        return 0, {}
        
    # Metric 1 & 2: Growth and Acceleration
    growths = []
    max_growth = 0.0
    max_acceleration = 0.0
    
    for i in range(1, len(pubs)):
        prev = pubs[i-1]
        curr = pubs[i]
        
        if prev > 0:
            growth = (curr - prev) / prev
        elif curr > 10:
            growth = float(curr)
        else:
            growth = 0.0
            
        growths.append(growth)
        if growth > max_growth:
            max_growth = growth
            
        if len(growths) >= 2:
            accel = growths[-1] - growths[-2]
            if accel > max_acceleration:
                max_acceleration = accel

    # Metric 3: Explosion Score
    explosion_score = max_pubs / median_pubs if median_pubs > 0 else float(max_pubs)
    
    # Metric 4: Volatility
    volatility = std_pubs / mean_pubs
    
    # Metric 5: Normalized Trend
    model = LinearRegression()
    model.fit(years, pubs)
    slope = model.coef_[0]
    normalized_slope = slope / mean_pubs
    
    # --- Data for Metrics 8, 9, 10 ---
    citations = np.array([c.get('citations', -1) for c in sorted_counts])
    has_citations = all(c != -1 for c in citations)
    
    citation_ratio_drop = False
    if has_citations:
        ratios = [c/p if p > 0 else 0 for c, p in zip(citations, pubs)]
        for i in range(1, len(ratios)):
            # Sharp drop defined as > 50% year-over-year crash
            if ratios[i-1] > 0 and (ratios[i] / ratios[i-1]) < 0.5:
                citation_ratio_drop = True
                break

    publisher_removed = metadata.get('publisher_removed_journals', 0) if metadata else 0
    max_special_issues = max([c.get('special_issues', 0) for c in sorted_counts])
    
    # --- Risk Scoring Engine ---
    risk_score = 0
    flags = []
    
    if max_growth > 2.0:
        risk_score += 1
        flags.append(f"High Growth ({max_growth:.2%} > 200%)")
        
    if max_acceleration > 1.5:
        risk_score += 1
        flags.append(f"High Acceleration ({max_acceleration:.2f} > 1.5)")
        
    if explosion_score > 5.0:
        risk_score += 1
        flags.append(f"Explosion Score ({explosion_score:.1f} > 5)")
        
    if volatility > 0.6:
        risk_score += 1
        flags.append(f"High Volatility ({volatility:.2f} > 0.6)")
        
    if normalized_slope > 0.3:
        risk_score += 1
        flags.append(f"Explosive Trend ({normalized_slope:.2f} > 0.3)")
    elif normalized_slope < -0.1:
        risk_score += 1
        flags.append(f"Declining Trend ({normalized_slope:.2f} < -0.1)")
        
    # Metric 6
    if lifetime < 5:
        risk_score += 1
        flags.append(f"Short Lifetime ({lifetime} yrs < 5)")
        
    # Metric 7
    if max_pubs > 1000:
        risk_score += 1
        flags.append(f"Abnormal Volume ({max_pubs} > 1000/yr)")
        
    # Metric 8
    if citation_ratio_drop:
        risk_score += 1
        flags.append(f"Citation Collapse")
        
    # Metric 9
    if publisher_removed > 3:
        risk_score += 1
        flags.append(f"Publisher Risk ({publisher_removed} removed > 3)")
        
    # Metric 10
    if max_special_issues > 50:
        risk_score += 1
        flags.append(f"Special Issue Explosion ({max_special_issues} > 50/yr)")

    metrics = {
        "lifetime": lifetime,
        "max_growth": round(max_growth, 2),
        "max_pubs": int(max_pubs),
        "max_acceleration": round(max_acceleration, 2),
        "explosion_score": round(explosion_score, 2),
        "volatility": round(volatility, 2),
        "normalized_slope": round(normalized_slope, 2),
        "flags": flags
    }
        
    return risk_score, metrics

if __name__ == "__main__":
    print("Testing 10-Metric Journal Risk Calculator...\n")
    
    # Mock Journal with ALL new flags
    suspicious = [
        {'year': 2022, 'count': 100, 'citations': 500, 'special_issues': 0},
        {'year': 2023, 'count': 400, 'citations': 1000, 'special_issues': 60},  # Special issue trigger, ratio = 2.5
        {'year': 2024, 'count': 1200, 'citations': 500, 'special_issues': 120}, # Volume > 1000, ratio = 0.4 (sharp drop!)
    ]
    metadata = {'publisher_removed_journals': 4} # Trigger publisher risk
    
    score, m = calculate_advanced_risk(suspicious, metadata)
    print(f"Risk Score: {score} / 10")
    for k, v in m.items(): print(f"  {k}: {v}")
