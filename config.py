"""Configuration management for the AI Receptionist system."""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    
    # LiveKit
    livekit_url: str = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    livekit_api_key: str = os.getenv("LIVEKIT_API_KEY", "")
    livekit_api_secret: str = os.getenv("LIVEKIT_API_SECRET", "")
    
    # Application
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./ai_receptionist.db")
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    
    # Timeouts (in seconds)
    supervisor_timeout: int = int(os.getenv("SUPERVISOR_TIMEOUT", "3600"))
    
    class Config:
        env_file = ".env"


# Global settings instance
settings = Settings()

