from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql://username:password@localhost:5432/payflow_db"
    secret_key: str = "your-super-secret-jwt-key-here-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    debug: bool = True
    log_level: str = "INFO"
    

settings = Settings()
