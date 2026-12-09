
from sqlalchemy import (
    Column, Integer, String, Boolean,
    DateTime, CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Medicine(Base):

    __tablename__ = "medicines"

    __table_args__ = (
        CheckConstraint(
            "stock_quantity >= 0",
            name="valid_medicine_stock"
        ),
    )

    id = Column(Integer, primary_key=True)

    name = Column(
        String(150),
        unique=True,
        nullable=False,
        index=True
    )

    stock_quantity = Column(
        Integer,
        nullable=False,
        default=0
    )

    active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
