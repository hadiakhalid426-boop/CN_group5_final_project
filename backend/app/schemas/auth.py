
from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator
)


DepartmentRole = Literal[
    "receptionist",
    "doctor",
    "lab",
    "pharmacy"
]

AccountRole = Literal["user", "admin"]


class RegisterRequest(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=72
    )

    account_role: AccountRole = "user"

    department_role: DepartmentRole | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if len(value) < 2:
            raise ValueError("Name is too short")

        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if len(value.encode("utf-8")) > 72:
            raise ValueError(
                "Password exceeds bcrypt's 72-byte limit"
            )

        return value

    @model_validator(mode="after")
    def validate_roles(self):

        if (
            self.account_role == "user"
            and self.department_role is None
        ):
            raise ValueError(
                "Normal users must have a department role"
            )

        if (
            self.account_role == "admin"
            and self.department_role is not None
        ):
            raise ValueError(
                "Administrators cannot have a department role"
            )

        return self


class LoginRequest(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=72
    )


class ChangePasswordRequest(BaseModel):

    current_password: str = Field(
        min_length=1,
        max_length=72
    )

    new_password: str = Field(
        min_length=8,
        max_length=72
    )

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value):

        if len(value.encode("utf-8")) > 72:
            raise ValueError(
                "Password exceeds bcrypt's 72-byte limit"
            )

        return value


class UserResponse(BaseModel):

    id: int

    name: str

    email: EmailStr

    account_role: AccountRole

    department_role: DepartmentRole | None

    active: bool

    model_config = {
        "from_attributes": True
    }
