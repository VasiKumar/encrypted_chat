"""
config.py
---------
Central configuration for the Encrypted Chat System.
All sensitive/config values are pulled here so app.py stays clean.
"""

import os
from dotenv import load_dotenv

# Base directory of the project (folder containing this file)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from the .env file
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    # Flask secret key - used for session signing, CSRF tokens, etc.
    # In production, set this via an environment variable instead of hardcoding.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-this-in-production-9f8a7d6c5b4e3f2a")

    # SQLite database location
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'database.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # AES encryption key (32 bytes for AES-256). MUST be kept secret in production.
    # Set via environment variable AES_SECRET_KEY (base64 or raw 32-char string).
    # If not provided, a fixed development key is used (NOT for production use).
    AES_SECRET_KEY = os.environ.get(
        "AES_SECRET_KEY", "0123456789abcdef0123456789abcdef"  # exactly 32 bytes
    )

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # SESSION_COOKIE_SECURE should be True when served over HTTPS in production
    SESSION_COOKIE_SECURE = False

    # CSRF protection settings (used by Flask-WTF)
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # tokens do not expire mid-session

    # Remember-me cookie duration for Flask-Login
    REMEMBER_COOKIE_DURATION = 60 * 60 * 24 * 7  # 7 days
