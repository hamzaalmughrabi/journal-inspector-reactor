import numpy as np
from sklearn.linear_model import LinearRegression

FEATURES = ['growth', 'acceleration', 'explosion_score', 'volatility', 'slope', 'shock', 'volume']

def calculate_slope(series):
    if len(series) < 3: return 0.0
    y = np.array(series).reshape(-1, 1)
    x = np.arange(len(series)).reshape(-1, 1)
    try:
        model = LinearRegression().fit(x, y)
        avg = np.mean(series) if np.mean(series) != 0 else 1
        return float(model.coef_[0][0] / avg)
    except:
        return 0.0

def get_engineered_features(volumes, index):
    """
    Calculates features for a specific index in a volumes list.
    volumes: List of document counts [count_y1, count_y2, ...]
    index: The current year index to calculate for.
    """
    if index < 2 or index >= len(volumes):
        return None
        
    current_vol = volumes[index]
    prev_vol = volumes[index-1] if volumes[index-1] > 0 else 1
    prev_vol_2 = volumes[index-2] if volumes[index-2] > 0 else 1
    
    # Growth & Acceleration
    growth = (current_vol - prev_vol) / prev_vol
    prev_growth = (prev_vol - prev_vol_2) / prev_vol_2
    acceleration = growth - prev_growth
    
    # Explosion Score
    hist_median = np.median(volumes[:index]) if index > 0 else 1
    explosion_score = current_vol / (hist_median if hist_median > 0 else 1)
    
    # Volatility (Last 5 years)
    window = volumes[max(0, index-4) : index+1]
    volatility = np.std(window) / (np.mean(window) if np.mean(window) > 0 else 1)
    
    # Slope (Last 3 years)
    short_window = volumes[max(0, index-2) : index+1]
    slope = calculate_slope(short_window)
    
    # Volume Shock
    shock = max(short_window) / (min(short_window) if min(short_window) > 0 else 1)
    
    return {
        "growth": round(growth, 4),
        "acceleration": round(acceleration, 4),
        "explosion_score": round(explosion_score, 4),
        "volatility": round(volatility, 4),
        "slope": round(slope, 4),
        "shock": round(shock, 4),
        "volume": current_vol
    }

def prepare_feature_vector(features_dict):
    """Converts feature dictionary to a format suitable for the ML model (X)."""
    return [features_dict[f] for f in FEATURES]
