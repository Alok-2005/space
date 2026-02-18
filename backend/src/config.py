"""
Environment Configuration
"""

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    NASA_API_KEY: Optional[str] = None
    
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    # Feature Flags
    ENABLE_NASA_NTRS: bool = True
    ENABLE_NOAA_SWPC: bool = True
    ENABLE_CELESTRAK: bool = True
    
    # Timing
    TELEMETRY_UPDATE_INTERVAL_MS: int = 1000
    SPACE_WEATHER_POLL_INTERVAL_S: int = 300
    ORBIT_PROPAGATION_INTERVAL_S: int = 1
    
    # LLM Configuration
    LLM_MODEL: str = "gpt-4-turbo-preview"
    LLM_TEMPERATURE: float = 0.1
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
