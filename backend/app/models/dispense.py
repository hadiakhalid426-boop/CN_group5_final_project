
from sqlalchemy import (
    Column, Integer, ForeignKey,
    DateTime, CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Dispense(Base):

    __tablename__ = "dispenses"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="valid_dispense_quantity"
        ),
    )

    id = Column(Integer, primary_key=True)

    prescription_id = Column(
        Integer,
        ForeignKey("prescriptions.id"),
        unique=True,
        nullable=False
    )

    dispensed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False)

    dispensed_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
