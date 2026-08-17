from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db"
    AUTH_MODE: str = "dev"
    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_EXPIRY_MINUTES: int = 480
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    AI_MODEL: str = ""
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ENABLE_AI_EXTRACTION: bool = True
    ALERT_BUDGET_THRESHOLD_PCT: int = 80
    ALERT_EXPIRY_DAYS_WARNING: int = 30
    BASE_CURRENCY: str = "USD"
    EXCHANGE_RATES: str = '{"USD":1,"EUR":1.08,"GBP":1.27,"INR":0.012}'

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
