"""
ArogyaVaani AI - Configuration Management
Loads optional .env files cleanly via python-dotenv (never fails if absent).
App MUST start without any .env file or API keys.
Empty or placeholder values are treated as unconfigured.
"""
import os
from enum import Enum
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load optional .env from backend/ or project root
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent
for _env_candidate in (_BACKEND_DIR / ".env", _ROOT_DIR / ".env"):
    if _env_candidate.exists():
        load_dotenv(dotenv_path=_env_candidate, override=True)

PLACEHOLDER_VALUES = {
    "", "your_key", "your_api_key", "your_gemini_key", "your_sarvam_key",
    "your_google_api_key", "changeme", "placeholder", "none", "null", "xxx"
}


def _clean_env(name: str, default: str = "") -> str:
    val = os.getenv(name, default).strip()
    if val.lower() in PLACEHOLDER_VALUES or val.lower().startswith("your_"):
        return ""
    return val


class AppMode(str, Enum):
    FULL_AI = "full_ai"
    BROWSER_ASSISTED = "browser_assisted"
    DEMO = "demo"
    AUTO = "auto"


class Settings:
    """Application settings loaded from environment with safe defaults."""

    def __init__(self):
        # App
        self.APP_NAME = "ArogyaVaani AI"
        self.APP_VERSION = "1.2.0"
        self.APP_MODE = os.getenv("APP_MODE", "auto").strip() or "auto"
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
        self.ENABLE_DEMO_MODE = os.getenv("ENABLE_DEMO_MODE", "true").lower() == "true"

        # Server
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "8000"))
        self.CORS_ORIGINS = [
            o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://frontend:3000").split(",") if o.strip()
        ]

        # Database (use writable /tmp on serverless read-only platforms like Vercel if DATABASE_URL is unset)
        raw_db_url = os.getenv("DATABASE_URL", "").strip()
        if raw_db_url.startswith("postgres://"):
            raw_db_url = "postgresql://" + raw_db_url[len("postgres://"):]
        is_serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
        self.IS_SERVERLESS = is_serverless
        default_sqlite = "sqlite:////tmp/arogyavaani.db" if is_serverless else "sqlite:///./data/arogyavaani.db"
        self.DATABASE_URL = raw_db_url or default_sqlite

        # Google Gemini & ADK
        from app.core.key_pool import gemini_key_pool, sarvam_key_pool
        self._gemini_key_pool = gemini_key_pool
        self._sarvam_key_pool = sarvam_key_pool
        self._gemini_key_pool.reload_keys()
        self._sarvam_key_pool.reload_keys()
        self.GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-2.5-flash"

        # Sarvam AI
        self.SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "").strip() or "saaras:v4"
        self.SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "").strip() or "bulbul:v4-flash"
        self.SARVAM_CHAT_MODEL = os.getenv("SARVAM_CHAT_MODEL", "").strip() or "sarvam-105b-conversations"
        self.SARVAM_API_BASE = os.getenv("SARVAM_API_BASE", "https://api.sarvam.ai").rstrip("/")
        self.LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower() or "auto"


        # LiveKit (optional)
        self.LIVEKIT_URL = _clean_env("LIVEKIT_URL")
        self.LIVEKIT_API_KEY = _clean_env("LIVEKIT_API_KEY")
        self.LIVEKIT_API_SECRET = _clean_env("LIVEKIT_API_SECRET")

        # Qdrant (optional)
        self.QDRANT_URL = _clean_env("QDRANT_URL")
        self.QDRANT_API_KEY = _clean_env("QDRANT_API_KEY")

        # Langfuse (optional observability)
        self.LANGFUSE_PUBLIC_KEY = _clean_env("LANGFUSE_PUBLIC_KEY")
        self.LANGFUSE_SECRET_KEY = _clean_env("LANGFUSE_SECRET_KEY")
        self.LANGFUSE_HOST = _clean_env("LANGFUSE_HOST")

        self._custom_google_key: Optional[str] = None
        self._custom_sarvam_key: Optional[str] = None

    @property
    def GOOGLE_API_KEY(self) -> str:
        if self._custom_google_key is not None:
            return self._custom_google_key
        return self._gemini_key_pool.get_active_key() or ""

    @GOOGLE_API_KEY.setter
    def GOOGLE_API_KEY(self, val: str):
        self._custom_google_key = val
        if val:
            self._gemini_key_pool.add_key(val)

    @property
    def SARVAM_API_KEY(self) -> str:
        if self._custom_sarvam_key is not None:
            return self._custom_sarvam_key
        return self._sarvam_key_pool.get_active_key() or ""

    @SARVAM_API_KEY.setter
    def SARVAM_API_KEY(self, val: str):
        self._custom_sarvam_key = val
        if val:
            self._sarvam_key_pool.add_key(val)

    @property
    def has_gemini(self) -> bool:
        return bool(self.GOOGLE_API_KEY)

    @property
    def has_sarvam(self) -> bool:
        return bool(self.SARVAM_API_KEY)

    @property
    def has_llm(self) -> bool:
        return self.has_gemini or self.has_sarvam

    @property
    def has_livekit(self) -> bool:
        return bool(self.LIVEKIT_URL and self.LIVEKIT_API_KEY and self.LIVEKIT_API_SECRET)

    @property
    def has_qdrant(self) -> bool:
        return bool(self.QDRANT_URL)

    @property
    def resolved_mode(self) -> AppMode:
        if self.APP_MODE == "auto":
            if self.has_gemini and self.has_sarvam:
                return AppMode.FULL_AI
            elif self.has_gemini or self.has_sarvam:
                return AppMode.BROWSER_ASSISTED
            else:
                return AppMode.DEMO
        try:
            return AppMode(self.APP_MODE)
        except ValueError:
            return AppMode.DEMO

    def get_status(self) -> dict:
        mode = self.resolved_mode
        return {
            "app_name": self.APP_NAME,
            "version": self.APP_VERSION,
            "mode": mode.value,
            "mode_label": {
                AppMode.FULL_AI: "Full AI Voice Mode (Gemini ADK + LangGraph + Sarvam AI)",
                AppMode.BROWSER_ASSISTED: "Partial AI + Browser-Assisted Voice Mode",
                AppMode.DEMO: "Demo Mode — External AI services are not configured"
            }.get(mode, "Demo Mode — External AI services are not configured"),
            "services": {
                "gemini": {
                    "configured": self.has_gemini,
                    "model": self.GEMINI_MODEL,
                    "key_pool": self._gemini_key_pool.get_status(),
                    "status_message": "Ready (ADK + google-genai)" if self.has_gemini else "GOOGLE_API_KEY not set (using deterministic engine)"
                },
                "sarvam": {
                    "configured": self.has_sarvam,
                    "stt_model": self.SARVAM_STT_MODEL,
                    "tts_model": self.SARVAM_TTS_MODEL,
                    "chat_model": self.SARVAM_CHAT_MODEL,
                    "key_pool": self._sarvam_key_pool.get_status(),
                    "status_message": "Ready (Saaras STT + Bulbul TTS + Sarvam LLM)" if self.has_sarvam else "SARVAM_API_KEY not set (using browser speech fallback)"
                },
                "llm": {
                    "configured": self.has_llm,
                    "default_provider": self.LLM_PROVIDER,
                    "providers": [p for p, ok in (("gemini", self.has_gemini), ("sarvam", self.has_sarvam)) if ok],
                },
                "livekit": {
                    "configured": self.has_livekit,
                    "status_message": "Ready" if self.has_livekit else "LiveKit keys not set (using turn-based voice/text)"
                },
                "qdrant": {
                    "configured": self.has_qdrant,
                    "status_message": "Ready" if self.has_qdrant else "Qdrant not set (using local curated keyword RAG)"
                },
                "langfuse": {
                    "configured": bool(self.LANGFUSE_PUBLIC_KEY),
                    "status_message": "Ready" if self.LANGFUSE_PUBLIC_KEY else "Langfuse not set (using local redacted logs)"
                },
                "database": {
                    "configured": True,
                    "url": "sqlite (embedded)",
                    "status_message": "Connected"
                },
            }
        }


settings = Settings()
