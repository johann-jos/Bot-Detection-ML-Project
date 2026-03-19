from pydantic_settings import BaseSettings
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SCRAPED_DATA_DIR = DATA_DIR / "scraped"
MODELS_DIR = BASE_DIR / "models"

# Ensure runtime directories exist
for d in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, SCRAPED_DATA_DIR, MODELS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

class ModelConfig(BaseSettings):
    random_state: int = 42
    test_size: float = 0.2
    n_estimators: int = 100
    learning_rate: float = 0.1
    max_depth: int = 6

class AppConfig(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    block_threshold: float = 0.8
    challenge_threshold: float = 0.5

class Config(BaseSettings):
    model: ModelConfig = ModelConfig()
    app: AppConfig = AppConfig()
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = DATA_DIR
    RAW_DATA_DIR: Path = RAW_DATA_DIR
    PROCESSED_DATA_DIR: Path = PROCESSED_DATA_DIR
    SCRAPED_DATA_DIR: Path = SCRAPED_DATA_DIR
    MODELS_DIR: Path = MODELS_DIR

config = Config()
