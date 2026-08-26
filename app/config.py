from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    APP_NAME: str = "Embeddable Widget & Lead-Capture Platform"
    ENVIRONMENT: str = "development"
    PORT: int = 8000
    
    JWT_SECRET_KEY: str = "super_secret_jwt_key_change_in_production_12345"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    
    DATABASE_URL: str = "sqlite:///./platform.db"
    
    RATE_LIMIT_PER_MINUTE: int = 60
    MAX_PAYLOAD_SIZE_BYTES: int = 102400  # 100 KB
    
    GEO_PROVIDER_A_URL: str = "http://ip-api.com/json/{ip}"
    GEO_PROVIDER_B_URL: str = "https://ipapi.co/{ip}/json/"
    GEO_TIMEOUT_SECONDS: float = 2.0

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
