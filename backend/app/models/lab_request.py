
from sqlalchemy import (
    Column, Integer, String, Text,
    DateTime, ForeignKey, CheckConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class LabRequest(Base):

    __tablename__ = "lab_requests"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed')",
            name="valid_lab_status"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    visit_id = Column(
        Integer,
        ForeignKey("visits.id"),
        nullable=False,
        index=True
    )

    requested_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    test_name = Column(String(150), nullable=False)

    instructions = Column(Text, nullable=True)

    status = Column(
        String(20),
        nullable=False,
        default="pending"
    )

    result = Column(Text, nullable=True)

    completed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
