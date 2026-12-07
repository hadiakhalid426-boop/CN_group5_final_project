
import bcrypt

from cryptography.fernet import Fernet

from app.config import FERNET_KEY


fernet = Fernet(FERNET_KEY.encode("utf-8"))


# Password hashing
def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password exceeds bcrypt's 72-byte limit")

    salt = bcrypt.gensalt()

    hashed = bcrypt.hashpw(
        password_bytes,
        salt
    )

    return hashed.decode("utf-8")


# Password verification
def verify_password(password: str, password_hash: str) -> bool:
    try:
        password_bytes = password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8")
        )

    except ValueError:
        return False


# Encrypt sensitive information
def encrypt_field(value: str) -> str:
    encrypted = fernet.encrypt(
        value.encode("utf-8")
    )

    return encrypted.decode("utf-8")


# Decrypt sensitive information
def decrypt_field(value: str) -> str:
    decrypted = fernet.decrypt(
        value.encode("utf-8")
    )

    return decrypted.decode("utf-8")


import jwt

from datetime import datetime, timedelta, timezone

from app.config import (
    JWT_SECRET,
    JWT_ALGORITHM,
    JWT_EXPIRY_MINUTES
)





# Generate an authentication token
def create_access_token(user_id: int) -> str:

    now = datetime.now(timezone.utc)

    expiry = now + timedelta(
        minutes=JWT_EXPIRY_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expiry
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    return token


# Verify and decode an authentication token
def decode_access_token(token: str) -> dict:

    payload = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        options={
            "require": ["sub", "iat", "exp"]
        }
    )

    return payload