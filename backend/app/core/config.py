from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str = "local-development-secret-change-before-deploy"
    ACCESS_TOKEN_MINUTES: int = Field(default=15, ge=1, le=60)
    REFRESH_TOKEN_DAYS: int = Field(default=14, ge=1, le=90)
    LOGIN_MAX_FAILURES: int = Field(default=5, ge=1)
    LOGIN_WINDOW_MINUTES: int = Field(default=15, ge=1)
    LOGIN_IP_MAX_FAILURES: int = Field(default=30, ge=1)
    MAX_RESUME_SIZE_MB: int = Field(default=10, ge=1, le=50)
    PRIVATE_STORAGE_ROOT: str = "private-resumes"
    APP_ENV: str = "development"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.APP_ENV == "production" and self.JWT_SECRET == "local-development-secret-change-before-deploy":
            raise ValueError("JWT_SECRET must be configured in production")
        if self.APP_ENV == "production" and len(self.JWT_SECRET) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 characters in production")
        if self.APP_ENV == "production" and (not self.CORS_ORIGINS or "*" in self.CORS_ORIGINS):
            raise ValueError("CORS_ORIGINS must explicitly list trusted production origins")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
