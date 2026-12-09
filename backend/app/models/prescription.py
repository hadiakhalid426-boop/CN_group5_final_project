
from sqlalchemy import (
    Column, Integer, String, Text,
    ForeignKey, DateTime, CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Prescription(Base):

    __tablename__ = "prescriptions"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="valid_prescription_quantity"
        ),
        CheckConstraint(
            "status IN ('pending', 'dispensed')",
            name="valid_prescription_status"
        ),
    )

    id = Column(Integer, primary_key=True)

    visit_id = Column(
        Integer,
        ForeignKey("visits.id"),
        nullable=False,
        index=True
    )

    doctor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    medicine_id = Column(
        Integer,
        ForeignKey("medicines.id"),
        nullable=False
    )

    dosage = Column(String(150), nullable=False)

    instructions = Column(Text, nullable=True)

    quantity = Column(Integer, nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="pending"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
