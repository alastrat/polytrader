"""Withdrawal model."""

from sqlalchemy import Column, Date, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class Withdrawal(BaseModel):
    """Profit withdrawal record."""

    __tablename__ = "withdrawals"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)

    # Withdrawal details
    amount = Column(Numeric(20, 6), nullable=False)
    tx_hash = Column(String(66), nullable=True)
    status = Column(String(20), default="pending")  # pending, success, failed
    withdrawal_type = Column(String(20), nullable=True)  # profit, full

    # Period
    period_start = Column(Date, nullable=True)
    period_end = Column(Date, nullable=True)
    gross_profit = Column(Numeric(20, 6), nullable=True)

    # Relationships
    bot = relationship("BotConfig", back_populates="withdrawals")

    def __repr__(self) -> str:
        return f"<Withdrawal(id={self.id}, amount={self.amount}, status={self.status})>"
