
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest


def test_valid_registration():

    user = RegisterRequest(
        name="Demo Doctor",
        email="doctor@example.com",
        password="DemoPassword123!",
        account_role="user",
        department_role="doctor"
    )

    assert user.department_role == "doctor"

    print("Valid staff registration schema PASSED")


def expect_invalid(label, **overrides):

    data = {
        "name": "Demo Doctor",
        "email": "doctor@example.com",
        "password": "DemoPassword123!",
        "account_role": "user",
        "department_role": "doctor"
    }

    data.update(overrides)

    try:
        RegisterRequest(**data)

    except ValidationError:
        print(f"{label} PASSED")

    else:
        raise AssertionError(
            f"{label} should have failed validation"
        )


if __name__ == "__main__":

    test_valid_registration()

    expect_invalid(
        "Invalid email rejection",
        email="not-an-email"
    )

    expect_invalid(
        "Short password rejection",
        password="123"
    )

    expect_invalid(
        "Invalid department rejection",
        department_role="manager"
    )

    expect_invalid(
        "Missing department rejection",
        department_role=None
    )

    expect_invalid(
        "Invalid administrator role combination rejection",
        account_role="admin",
        department_role="doctor"
    )

    print("\nAll authentication schema tests PASSED")
