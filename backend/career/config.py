import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    MONGO_URL: str = os.environ["MONGO_URL"]
    DB_NAME: str = os.environ["DB_NAME"]
    JWT_SECRET: str = os.environ.get("JWT_SECRET", "dev-secret-change-me")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 60 * 12
    REFRESH_TOKEN_DAYS: int = 7
    ADMIN_EMAIL: str = os.environ.get("ADMIN_EMAIL", "demo@aicareer.dev")
    ADMIN_PASSWORD: str = os.environ.get("ADMIN_PASSWORD", "Demo1234!")
    EMERGENT_LLM_KEY: str = os.environ.get("EMERGENT_LLM_KEY", "")
    APP_NAME: str = os.environ.get("APP_NAME", "ai-career-agent")
    LLM_PROVIDER: str = os.environ.get("LLM_PROVIDER", "openai")
    LLM_MODEL: str = os.environ.get("LLM_MODEL", "gpt-5.4")
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB


settings = Settings()
