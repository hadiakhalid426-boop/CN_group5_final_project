
from sqlalchemy import (
    Integer,
    String,
    Boolean,
    DateTime,
    CheckConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from typing import Optional

from app.database import Base


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "account_role IN ('user', 'admin')",
            name="valid_account_role"
        ),
        CheckConstraint(
            """
            (account_role = 'admin' AND department_role IS NULL)
            OR
            (account_role = 'user'
             AND department_role IS NOT NULL
             AND department_role IN (
                'receptionist', 'doctor', 'lab', 'pharmacy'
             ))
            """,
            name="valid_department_role"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    account_role: Mapped[str] = mapped_column(
        String(20),
        default="user",
        nullable=False
    )

    department_role: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
