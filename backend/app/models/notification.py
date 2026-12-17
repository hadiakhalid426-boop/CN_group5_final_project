
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index
from sqlalchemy.sql import func

from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    recipient_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    event_type = Column(String(100), nullable=False)

    # ID of the related record, not the clinical record contents.
    record_id = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    read_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index(
            "ix_notifications_recipient_created",
            "recipient_id",
            "created_at"
        ),
    )
