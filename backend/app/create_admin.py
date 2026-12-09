
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.database import SessionLocal
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.security import hash_password


def create_admin():

    print("MediConnect Administrator Setup\n")

    name = input("Administrator name: ").strip()

    email = input("Administrator email: ").strip().lower()

    password = getpass("Administrator password: ")

    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return

    try:
        validated = RegisterRequest(
            name=name,
            email=email,
            password=password,
            account_role="admin",
            department_role=None
        )

    except ValidationError:
        print("Invalid administrator details.")
        return

    with SessionLocal() as db:

        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            print("An account with this email already exists.")
            return

        admin = User(
            name=validated.name,
            email=str(validated.email).lower(),
            password_hash=hash_password(password),
            account_role="admin",
            department_role=None,
            active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdministrator created successfully.")
        print("User ID:", admin.id)
        print("Email:", admin.email)
        print("Account role:", admin.account_role)


if __name__ == "__main__":
    create_admin()
