"""Outbox event model for reliable async message delivery.

Implements the Transactional Outbox pattern to ensure reliable delivery
of events to external systems (e.g., factory ERP systems).
"""
import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import CheckConstraint, DateTime, Integer, JSON, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class OutboxStatus(str, Enum):
    """Outbox event processing status."""
    PENDING = "PENDING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class OutboxEvent(Base):
    """Outbox event for reliable async message delivery.
    
    Stores events that need to be delivered to external systems.
    The background worker processes these events and updates their status.
    """
    __tablename__ = "outbox_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    event_type: Mapped[str] = mapped_column(
        String(100), 
        nullable=False, 
        index=True
    )
    payload: Mapped[dict] = mapped_column(
        JSON, 
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), 
        default=OutboxStatus.PENDING, 
        index=True,
        nullable=False
    )
    retry_count: Mapped[int] = mapped_column(
        Integer, 
        default=0, 
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime, 
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING', 'PROCESSED', 'FAILED')",
            name="check_outbox_status"
        ),
        CheckConstraint(
            "retry_count >= 0",
            name="check_retry_count_non_negative"
        ),
    )