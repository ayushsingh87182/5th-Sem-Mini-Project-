"""Environment-driven configuration for the AETHER dashboard."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    API_URL: str = os.getenv("AETHER_API_URL", "http://127.0.0.1:8000").rstrip("/")
    REFRESH_SECONDS: int = int(os.getenv("REFRESH_SECONDS", "5"))
    MOCK_MODE: bool = os.getenv("MOCK_MODE", "true").lower() in {"1", "true", "yes"}
    REQUEST_TIMEOUT: float = float(os.getenv("REQUEST_TIMEOUT", "8"))
    CHAT_TIMEOUT: float = float(os.getenv("CHAT_TIMEOUT", "60"))

settings = Settings()
