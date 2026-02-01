"""Audit log model."""

from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from src.db.models.base import BaseModel


class AuditLog(BaseModel):
    """Audit log for tracking changes and events."""

    __tablename__ = "audit_logs"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=True)

    # Event details
    event_type = Column(String(50), nullable=False, index=True)
    entity_type = Column(String(50), nullable=True)
    entity_id = Column(UUID(as_uuid=True), nullable=True)

    # Change tracking
    old_value = Column(JSONB, nullable=True)
    new_value = Column(JSONB, nullable=True)

    # Additional data
    extra_data = Column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, event={self.event_type})>"
