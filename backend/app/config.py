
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


# JWT configuration
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRY_MINUTES = int(
    os.getenv("JWT_EXPIRY_MINUTES", "30")
)

# Encryption configuration
FERNET_KEY = os.getenv("FERNET_KEY")

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is missing from .env")

if not FERNET_KEY:
    raise RuntimeError("FERNET_KEY is missing from .env")