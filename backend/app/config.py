
import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the backend directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from backend/.env
load_dotenv(BASE_DIR / ".env")

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL")

# Network configuration
SERVER_IP = os.getenv("SERVER_IP")

# Cookie configuration
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

if not SERVER_IP:
    raise RuntimeError("SERVER_IP is missing from .env")
