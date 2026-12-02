"""Runtime settings, read from environment variables with local-development defaults."""

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATIC_DIR = BACKEND_DIR.parent / "frontend" / "out"
DEFAULT_DATABASE_PATH = BACKEND_DIR / "data" / "prelegal.db"


@dataclass(frozen=True)
class Settings:
    database_path: Path
    static_dir: Path | None
    jwt_secret: str
    cookie_secure: bool


def load_settings() -> Settings:
    static_dir_env = os.environ.get("STATIC_DIR")
    static_dir = Path(static_dir_env) if static_dir_env else DEFAULT_STATIC_DIR
    database_path = Path(os.environ.get("DATABASE_PATH", DEFAULT_DATABASE_PATH))
    # Without an explicit secret, a random one is generated per process. Combined with the
    # database being recreated on every start, this means all sessions end on restart.
    jwt_secret = os.environ.get("JWT_SECRET") or secrets.token_urlsafe(32)
    cookie_secure = os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    return Settings(
        database_path=database_path,
        static_dir=static_dir,
        jwt_secret=jwt_secret,
        cookie_secure=cookie_secure,
    )
