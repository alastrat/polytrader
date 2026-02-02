"""Bot configuration model."""

from decimal import Decimal

from sqlalchemy import Boolean, Column, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class BotConfig(BaseModel):
    """Trading bot configuration."""

    __tablename__ = "bot_configs"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)

    # Capital
    initial_capital = Column(Numeric(20, 6), nullable=False)
    current_capital = Column(Numeric(20, 6), nullable=False)

    # Risk settings
    max_drawdown_pct = Column(Numeric(5, 2), default=Decimal("20.00"))
    profit_withdrawal_pct = Column(Numeric(5, 2), default=Decimal("50.00"))
    withdrawal_frequency = Column(String(20), default="weekly")

    # State
    is_active = Column(Boolean, default=False)
    mode = Column(String(20), default="paper")  # paper, live

    # Relationships
    user = relationship("User", back_populates="bots")
    strategies = relationship(
        "Strategy", back_populates="bot", cascade="all, delete-orphan"
    )
    positions = relationship(
        "Position", back_populates="bot", cascade="all, delete-orphan"
    )
    orders = relationship("Order", back_populates="bot", cascade="all, delete-orphan")
    snapshots = relationship(
        "DailySnapshot", back_populates="bot", cascade="all, delete-orphan"
    )
    withdrawals = relationship(
        "Withdrawal", back_populates="bot", cascade="all, delete-orphan"
    )
    agents = relationship(
        "Agent", back_populates="bot", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<BotConfig(id={self.id}, name={self.name}, mode={self.mode})>"

    @property
    def is_live(self) -> bool:
        """Check if bot is in live trading mode."""
        return self.mode == "live" and self.is_active

    @property
    def pnl(self) -> Decimal:
        """Calculate total P&L."""
        return self.current_capital - self.initial_capital

    @property
    def pnl_pct(self) -> Decimal:
        """Calculate P&L percentage."""
        if self.initial_capital == 0:
            return Decimal("0")
        return (self.pnl / self.initial_capital) * 100
