from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://flash:flash@localhost:5433/flashsale"
    redis_url: str = "redis://localhost:6379/0"
    reservation_ttl_seconds: int = 300
    expire_sync_interval_seconds: int = 15


settings = Settings()
