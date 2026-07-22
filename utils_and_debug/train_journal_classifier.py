import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score
import joblib
import os

INPUT_FILE = "ml_feature_set.csv"
MODEL_FILE = "journal_risk_model.joblib"

def train_model():
    print(f"Loading feature set from {INPUT_FILE}...")
    if not os.path.exists(INPUT_FILE):
        print("Error: Feature file not found. Run Phase 3 first.")
        return

    df = pd.read_csv(INPUT_FILE)
    
    # Drop ISSN and Year for training, but keep them if needed for tracking
    features = ['growth', 'acceleration', 'explosion_score', 'volatility', 'slope', 'shock', 'volume']
    X = df[features]
    y = df['label']
    
    # Handling potential NaNs or infinite values from engineering
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    
    print(f"Dataset Size: {len(df)} records")
    print(f"Class Distribution: \n{y.value_counts()}")
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    print("\n--- Model Performance ---")
    print(classification_report(y_test, y_pred))
    print(f"ROC-AUC Score: {roc_auc_score(y_test, y_prob):.4f}")
    
    # Feature Importance
    importances = pd.Series(model.feature_importances_, index=features).sort_values(ascending=False)
    print("\nFeature Importances:")
    print(importances)
    
    # Save Model
    print(f"\nSaving model to {MODEL_FILE}")
    joblib.dump(model, MODEL_FILE)
    print("Optimization Phase 4 Complete.")

if __name__ == "__main__":
    train_model()
