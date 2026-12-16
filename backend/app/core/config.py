from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    APP_NAME: str = "SpeakSpace"
    APP_ENV: Literal["development", "test", "production"] = "development"
    DEBUG: bool = False

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "speakspace"
    DB_PASSWORD: SecretStr
    DB_NAME: str = "speakspace"

    JWT_SECRET_KEY: SecretStr = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, gt=0)

    REDIS_URL: str = "redis://localhost:6379/0"

    LIVEKIT_URL: str = "ws://localhost:7880"
    LIVEKIT_PUBLIC_URL: str = "ws://localhost:7880"
    LIVEKIT_API_KEY: str
    LIVEKIT_API_SECRET: SecretStr = Field(min_length=32)
    LIVEKIT_AGENT_NAME: str = "speakspace-conversation"
    LIVEKIT_JOIN_TOKEN_MINUTES: int = Field(default=5, gt=0)
    AGENT_IDLE_PROCESSES: int = Field(default=1, ge=0)
    DAILY_SESSION_LIMIT: int = Field(default=3, ge=0)

    GEMINI_API_KEY: SecretStr | None = None
    GEMINI_LLM_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_STT_MODEL: str = "gemini-3.5-transcribe-live"
    GEMINI_TTS_MODEL: str = "gemini-3.8-flash-lite-tts"
    GEMINI_EVAL_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_LISTEN_MODEL: str = "gemini-3.5-flash"

    TTS_PROVIDER: Literal["kokoro", "gemini"] = "kokoro"
    KOKORO_URL: str = "http://host.docker.internal:8880"

    RECORDINGS_DIR: str = "/recordings"

    @property
    def DATABASE_URL(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
