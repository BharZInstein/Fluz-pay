from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://username:password@localhost:5432/payflow_db"
    
    # JWT Settings
    secret_key: str = "your-super-secret-jwt-key-here-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # AWS Settings
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    s3_bucket_name: str = "payflow-transactions"
    
    # Application Settings
    debug: bool = True
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"


settings = Settings()
