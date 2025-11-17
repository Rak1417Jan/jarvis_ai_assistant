from pydantic_settings import BaseSettings
from pydantic import SecretStr

class Settings(BaseSettings):
    # LiveKit Configuration
    LIVEKIT_API_KEY: str
    LIVEKIT_API_SECRET: str
    LIVEKIT_WS_URL: str = "wss://your-livekit-instance.livekit.cloud"
    
    # Gemini Configuration
    GEMINI_API_KEY: str
    
    # Application Settings
    DEBUG: bool = True
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'

settings = Settings()
