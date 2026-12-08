
from app.security import (
    hash_password,
    verify_password,
    encrypt_field,
    decrypt_field
)


def test_password_hashing():
    password = "DemoPassword123!"

    hashed = hash_password(password)

    print("Original demo password:", password)
    print("Hashed password:", hashed)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)

    # Random salts should produce different hashes
    assert hash_password(password) != hashed

    print("Password hashing tests PASSED")


def test_encryption():
    phone = "03000000000"

    encrypted = encrypt_field(phone)
    decrypted = decrypt_field(encrypted)

    print("\nOriginal fictional phone:", phone)
    print("Encrypted phone:", encrypted)
    print("Decrypted phone:", decrypted)

    assert encrypted != phone
    assert decrypted == phone

    print("Fernet encryption tests PASSED")


if __name__ == "__main__":
    test_password_hashing()
    test_encryption()

    print("\nAll security tests PASSED")
