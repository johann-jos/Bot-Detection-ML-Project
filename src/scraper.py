import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from src.config import config

def generate_session(session_id, is_bot=False):
    num_requests = random.randint(50, 200) if is_bot else random.randint(10, 50)
    
    start_time = datetime.now() - timedelta(days=random.randint(0, 30))
    current_time = start_time
    
    records = []
    
    # Bots might have very consistent intervals or very fast bursts
    # Humans have higher variance and slower intervals
    
    browser_family = random.choice(["Chrome", "Firefox", "Safari"])
    if is_bot and random.random() < 0.3:
        browser_family = "python-requests/2.25.1"
        
    for i in range(num_requests):
        if is_bot:
            interval_ms = random.gauss(500, 50)  # Very consistent, fast
        else:
            interval_ms = random.gauss(3000, 2000) # Slower, variable
            interval_ms = max(100, interval_ms)
            
        current_time += timedelta(milliseconds=interval_ms)
        
        # Bots might have higher error rates 
        status_code = 404 if is_bot and random.random() < 0.2 else 200
        
        records.append({
            "session_id": session_id,
            "timestamp": current_time.isoformat(),
            "path": random.choice(["/login", "/products", "/checkout", "/api/data", "/"]),
            "status_code": status_code,
            "user_agent": browser_family,
            "is_bot": int(is_bot)
        })
        
    return pd.DataFrame(records)

def generate_dataset(num_sessions=100, bot_ratio=0.3):
    frames = []
    for i in range(num_sessions):
        is_bot = random.random() < bot_ratio
        df_session = generate_session(f"sess_{i:04d}", is_bot=is_bot)
        frames.append(df_session)
        
    df = pd.concat(frames, ignore_index=True)
    
    output_path = config.SCRAPED_DATA_DIR / "synthetic_traffic.csv"
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} records for {num_sessions} sessions -> {output_path}")

if __name__ == "__main__":
    np.random.seed(config.model.random_state)
    random.seed(config.model.random_state)
    generate_dataset(num_sessions=500, bot_ratio=0.4)
