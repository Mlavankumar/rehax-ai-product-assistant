"""Configuration loader and constants for the ReHAX AI Product Assistant backend."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
ENV_PATH = BACKEND_DIR / ".env"

# Load backend/.env if present
load_dotenv(dotenv_path=ENV_PATH)

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()

GENERATION_MODEL: str = "gemini-2.5-flash"
GENERATION_FALLBACK_MODELS: list[str] = [
    "gemini-3.1-flash-lite-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-flash-latest",
]
EMBEDDING_MODEL: str = "gemini-embedding-001"
EMBEDDING_FALLBACK_MODEL: str = "text-embedding-004"

KNOWLEDGE_BASE_PATH: Path = (BACKEND_DIR / "../knowledge/rehax_knowledge_base.json").resolve()
CHROMA_PERSIST_DIR: Path = BACKEND_DIR / "chroma_db"
CHROMA_COLLECTION_NAME: str = "rehax_catalogue"
ENQUIRIES_FILE_PATH: Path = BACKEND_DIR / "data" / "enquiries.json"

_extra_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

ALLOWED_ORIGINS: list[str] = list(
    dict.fromkeys(
        [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            *_extra_origins,
        ]
    )
)
ALLOWED_ORIGIN_REGEX: str = r"https://.*\.vercel\.app"


def is_gemini_configured() -> bool:
    """Return True if a non-placeholder GEMINI_API_KEY is configured."""
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != "your_gemini_api_key_here"


def require_gemini_api_key() -> str:
    """Validate and return GEMINI_API_KEY, raising a clear error if missing."""
    if not is_gemini_configured():
        raise ValueError(
            "GEMINI_API_KEY is not configured. Please set a valid key in backend/.env "
            "(see backend/.env.example)."
        )
    return GEMINI_API_KEY
