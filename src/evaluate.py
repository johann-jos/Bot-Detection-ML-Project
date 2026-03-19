import pandas as pd
import numpy as np
import pickle
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from src.config import config
import json

def evaluate_model():
    model_path = config.MODELS_DIR / "xgboost_model.pkl"
    test_data_path = config.PROCESSED_DATA_DIR / "test_data.csv"
    
    if not model_path.exists() or not test_data_path.exists():
        print("Model or test data not found. Run train.py first.")
        return
        
    with open(model_path, "rb") as f:
        saved_data = pickle.load(f)
        clf = saved_data["model"]
        feature_cols = saved_data["features"]
        
    df_test = pd.read_csv(test_data_path)
    X_test = df_test[feature_cols]
    y_test = df_test["is_bot"]
    
    y_pred = clf.predict(X_test)
    y_pred_proba = clf.predict_proba(X_test)[:, 1]
    
    metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred)),
        "recall": float(recall_score(y_test, y_pred)),
        "f1": float(f1_score(y_test, y_pred)),
        "auc": float(roc_auc_score(y_test, y_pred_proba))
    }
    
    # Confusion matrix
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    metrics["confusion_matrix"] = {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}
    
    print("Evaluation Metrics:")
    for k, v in metrics.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
        else:
            print(f"  {k}: {v}")
            
    # Save metrics
    metrics_path = config.MODELS_DIR / "metrics.json"
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=4)
        
    print(f"Metrics saved to {metrics_path}")

if __name__ == "__main__":
    evaluate_model()
