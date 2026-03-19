import mimetypes
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Optional
import pandas as pd
import numpy as np
import pickle
from datetime import datetime
from src.config import config
from src.features import FeatureExtractor

app = FastAPI(title="Bot Detection API", version="1.0.0")

# Global variables for model and feature extractor
model = None
feature_cols = None
extractor = FeatureExtractor()

class RequestLog(BaseModel):
    timestamp: str
    path: str
    status_code: int
    user_agent: str

class SessionTelemetry(BaseModel):
    session_id: str
    requests: List[RequestLog]

class ScoreResponse(BaseModel):
    session_id: str
    bot_score: float
    decision: str  # "allow", "challenge", "block"
    features: dict

@app.on_event("startup")
def load_model():
    global model, feature_cols
    model_path = config.MODELS_DIR / "xgboost_model.pkl"
    if model_path.exists():
        with open(model_path, "rb") as f:
            saved_data = pickle.load(f)
            model = saved_data["model"]
            feature_cols = saved_data["features"]
        print(f"Loaded model from {model_path}")
    else:
        print(f"Warning: Model not found at {model_path}. Please train the model first.")

@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": model is not None}

@app.post("/score", response_model=ScoreResponse)
def score_session(telemetry: SessionTelemetry):
    if model is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
        
    if not telemetry.requests:
        raise HTTPException(status_code=400, detail="No requests in telemetry")
        
    # Convert payload to DataFrame
    records = []
    for req in telemetry.requests:
        records.append({
            "session_id": telemetry.session_id,
            "timestamp": req.timestamp,
            "path": req.path,
            "status_code": req.status_code,
            "user_agent": req.user_agent
        })
        
    df = pd.DataFrame(records)
    
    # Extract features
    try:
        df_features = extractor.extract_features(df)
        if df_features.empty:
            raise ValueError("Failed to extract features")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature extraction failed: {str(e)}")
        
    # Get the single row of features
    feature_row = df_features.iloc[0]
    
    # Prepare input for model matching exact feature columns
    # Handle missing cols and cast numpy types to native python floats
    X_dict = {col: float(feature_row.get(col, 0)) for col in feature_cols}
    X_df = pd.DataFrame([X_dict])
    
    # Predict bot probability
    try:
        bot_prob = float(model.predict_proba(X_df)[0, 1])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model inference failed: {str(e)}")
        
    # Decision logic
    if bot_prob >= config.app.block_threshold:
        decision = "block"
    elif bot_prob >= config.app.challenge_threshold:
        decision = "challenge"
    else:
        decision = "allow"
        
    return ScoreResponse(
        session_id=telemetry.session_id,
        bot_score=bot_prob,
        decision=decision,
        features=X_dict
    )

@app.get("/metrics")
def get_metrics():
    import json
    metrics_path = config.MODELS_DIR / "metrics.json"
    if metrics_path.exists():
        with open(metrics_path, "r") as f:
            return json.load(f)
    return {}

@app.get("/sessions")
def get_sessions():
    features_path = config.PROCESSED_DATA_DIR / "features.csv"
    if features_path.exists():
        df = pd.read_csv(features_path).tail(50)
        df.replace([np.inf, -np.inf], 0, inplace=True)
        df.fillna(0, inplace=True)
        return df.to_dict(orient="records")
    return []

app.mount("/", StaticFiles(directory=str(config.BASE_DIR / "frontend"), html=True), name="frontend")
