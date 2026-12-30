from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = ""
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-1.5-flash"
    GEMINI_API_KEY: str = ""  # For PYQ service (same as GOOGLE_API_KEY)

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    USE_OPENAI: bool = False

    OPENROUTER_API_KEY: str = ""
    USE_OPENROUTER: bool = False

    DIFY_API_KEY: str = ""
    DIFY_DATASET_API_KEY: str = ""

    CHROMA_PERSIST_DIRECTORY: str = "./vector_db"
    UPLOAD_DIR: str = "./documents"
    MAX_FILE_SIZE_MB: int = 20

    CHUNK_SIZE: int = 800  # Optimized: 700-1000 range (was 1000)
    CHUNK_OVERLAP: int = 100  # Optimized: Reduced from 200
    TOP_K_RESULTS: int = 5

    ALLOWED_ORIGINS: list = ["http://localhost:3000", "http://localhost:3001"]

    class Config:
        env_file = ".env"
        extra = "ignore"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Use GOOGLE_API_KEY if GEMINI_API_KEY not set
        if not self.GEMINI_API_KEY and self.GOOGLE_API_KEY:
            self.GEMINI_API_KEY = self.GOOGLE_API_KEY


settings = Settings()
