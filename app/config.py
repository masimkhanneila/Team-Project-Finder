"""Environment-backed configuration. Never commit a real .env."""
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "120"))


def ensure_configured() -> None:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing. Copy .env.example to .env and edit it.")
    if len(JWT_SECRET_KEY) < 32 or JWT_SECRET_KEY.startswith("replace_with_"):
        raise RuntimeError("Set a unique JWT_SECRET_KEY of at least 32 characters in .env")
