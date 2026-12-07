
import jwt

from datetime import datetime, timedelta, timezone

from app.config import JWT_SECRET, JWT_ALGORITHM

from app.security import (
    create_access_token,
    decode_access_token
)


def test_valid_token():

    token = create_access_token(user_id=1)

    payload = decode_access_token(token)

    assert payload["sub"] == "1"

    header = jwt.get_unverified_header(token)

    assert header["alg"] == "HS256"

    print("JWT header:", header)
    print("JWT payload:", payload)

    print("Valid token test PASSED")


def test_modified_token():

    token = create_access_token(user_id=1)

    header, payload, signature = token.split(".")

    replacement = "A" if signature[0] != "A" else "B"

    modified_signature = replacement + signature[1:]

    modified_token = (
        f"{header}.{payload}.{modified_signature}"
    )

    try:
        decode_access_token(modified_token)

    except jwt.InvalidSignatureError:
        print("Modified token rejection PASSED")

    else:
        raise AssertionError(
            "Modified token should have been rejected"
        )


def test_expired_token():

    now = datetime.now(timezone.utc)

    expired_payload = {
        "sub": "1",
        "iat": now - timedelta(minutes=60),
        "exp": now - timedelta(minutes=30)
    }

    expired_token = jwt.encode(
        expired_payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    try:
        decode_access_token(expired_token)

    except jwt.ExpiredSignatureError:
        print("Expired token rejection PASSED")

    else:
        raise AssertionError(
            "Expired token should have been rejected"
        )


if __name__ == "__main__":

    test_valid_token()
    test_modified_token()
    test_expired_token()

    print("\nAll JWT tests PASSED")
