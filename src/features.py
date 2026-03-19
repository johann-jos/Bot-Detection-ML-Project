import pandas as pd
import numpy as np

class FeatureExtractor:
    def __init__(self):
        pass
        
    def extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Assumes df has columns: session_id, timestamp, path, status_code, user_agent
        Returns a DataFrame with one row per session_id and computed features.
        """
        if "timestamp" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["timestamp"]):
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            
        features = []
        
        for session_id, group in df.groupby("session_id"):
            group = group.sort_values("timestamp")
            
            # Temporal features
            inter_request_times = group["timestamp"].diff().dt.total_seconds().dropna()
            
            if len(inter_request_times) > 0:
                interval_mean = inter_request_times.mean()
                interval_std = inter_request_times.std()
                interval_cv = interval_std / interval_mean if interval_mean > 0 else 0
            else:
                interval_mean = 0
                interval_std = 0
                interval_cv = 0
                
            # Behavioral
            total_requests = len(group)
            duration_sec = (group["timestamp"].max() - group["timestamp"].min()).total_seconds()
            req_per_sec = total_requests / duration_sec if duration_sec > 0 else total_requests
            
            # Error rate
            error_rate = (group["status_code"] >= 400).mean()
            
            # UA features
            ua_list = group["user_agent"].unique()
            ua_consistency = 0 if len(ua_list) > 1 else 1
            has_python_ua = 1 if any("python" in str(ua).lower() for ua in ua_list) else 0

            # Label if available
            is_bot = group["is_bot"].iloc[0] if "is_bot" in group.columns else -1
            
            f_dict = {
                "session_id": session_id,
                "interval_mean": interval_mean,
                "interval_std": interval_std,
                "interval_cv": interval_cv,
                "total_requests": total_requests,
                "req_per_sec": req_per_sec,
                "error_rate": error_rate,
                "ua_consistency": ua_consistency,
                "has_python_ua": has_python_ua,
            }
            if is_bot != -1:
                f_dict["is_bot"] = is_bot
                
            features.append(f_dict)
            
        df_features = pd.DataFrame(features)
        
        # Replace infs with Nans and median impute or leave to pipeline
        df_features.replace([np.inf, -np.inf], np.nan, inplace=True)
        df_features.fillna(0, inplace=True)
        return df_features

if __name__ == "__main__":
    from src.config import config
    
    input_path = config.SCRAPED_DATA_DIR / "synthetic_traffic.csv"
    if input_path.exists():
        df = pd.read_csv(input_path)
        extractor = FeatureExtractor()
        df_features = extractor.extract_features(df)
        
        output_path = config.PROCESSED_DATA_DIR / "features.csv"
        df_features.to_csv(output_path, index=False)
        print(f"Extracted {len(df_features)} session features -> {output_path}")
    else:
        print(f"Data not found at {input_path}. Please run scraper.py first.")
