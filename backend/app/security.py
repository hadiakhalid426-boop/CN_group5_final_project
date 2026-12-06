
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
