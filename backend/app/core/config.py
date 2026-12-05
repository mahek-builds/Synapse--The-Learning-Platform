from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    COHERE_API_KEY:str
    SUPABASE_URL:str
    SUPABASE_KEY:str
    SUPABASE_JWT_SECRET:str
    DEVELOPMENT_MODE: bool = False
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings=Settings()


