import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from src.config import config
import json

def train_model():
    input_path = config.PROCESSED_DATA_DIR / "features.csv"
    if not input_path.exists():
        print(f"Features not found at {input_path}. Run features.py first.")
        return
        
    df = pd.read_csv(input_path)
    
    # We need to drop session_id from features
    if "is_bot" not in df.columns:
        print("Dataset has no labels!")
        return
        
    X = df.drop(columns=["session_id", "is_bot"])
    y = df["is_bot"]
    
    # Stratified split to keep bot ratio
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.model.test_size, random_state=config.model.random_state, stratify=y
    )
    
    # Handle class imbalance
    scale_pos_weight = (len(y_train) - sum(y_train)) / sum(y_train) if sum(y_train) > 0 else 1
    
    print(f"Training XGBoost on {len(X_train)} samples (scale_pos_weight={scale_pos_weight:.2f})")
    
    clf = XGBClassifier(
        n_estimators=config.model.n_estimators,
        learning_rate=config.model.learning_rate,
        max_depth=config.model.max_depth,
        scale_pos_weight=scale_pos_weight,
        random_state=config.model.random_state,
        eval_metric="logloss"
    )
    
    clf.fit(X_train, y_train)
    
    # Save the model
    model_path = config.MODELS_DIR / "xgboost_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({
            "model": clf,
            "features": list(X.columns)
        }, f)
        
    print(f"Model saved to {model_path}")
    
    # Save test set for evaluation
    test_data_path = config.PROCESSED_DATA_DIR / "test_data.csv"
    df_test = X_test.copy()
    df_test["is_bot"] = y_test
    df_test.to_csv(test_data_path, index=False)
    print(f"Test data saved to {test_data_path}")

if __name__ == "__main__":
    train_model()
