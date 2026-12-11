import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"
    
    MODELS_DIR = BASE_DIR / "models"
    ARTIFACTS_DIR = BASE_DIR / "artifacts"
    
    SUPPORTED_CONFIGURATIONS = ["33", "27", "24", "21", "14"]
    
    API_VERSION = "1.0.0"
    API_TITLE = "Malware Detection API"
    API_DESCRIPTION = "REST API for malware detection using deep learning"
    
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:4200,http://127.0.0.1:4200").split(",")
    
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    MODEL_CACHE_SIZE = 5


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.getenv("SECRET_KEY")
    
    def __init__(self):
        if not self.SECRET_KEY:
            raise ValueError("SECRET_KEY must be set in production")


class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    SECRET_KEY = "test-secret-key-for-testing-only"
    MODELS_DIR = BASE_DIR / "tests" / "fixtures" / "models"


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
