"""Position model."""

from decimal import Decimal

from sqlalchemy import Column, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class Position(BaseModel):
    """Trading position."""

    __tablename__ = "positions"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)
    strategy_id = Column(UUID(as_uuid=True), ForeignKey("strategies.id"), nullable=True)
    market_id = Column(String(100), ForeignKey("markets.id"), nullable=False)
    outcome_id = Column(String(100), ForeignKey("market_outcomes.id"), nullable=False)

    # Position details
    side = Column(String(10), nullable=False)  # buy, sell
    quantity = Column(Numeric(20, 6), nullable=False)
    avg_entry_price = Column(Numeric(10, 6), nullable=False)
    current_price = Column(Numeric(10, 6), nullable=True)
    unrealized_pnl = Column(Numeric(20, 6), nullable=True)

    # Status
    status = Column(String(20), default="open")  # open, closed, liquidated
    closed_at = Column(DateTime(timezone=True), nullable=True)
    close_reason = Column(String(50), nullable=True)

    # Relationships
    bot = relationship("BotConfig", back_populates="positions")
    strategy = relationship("Strategy", back_populates="positions")
    market = relationship("Market", back_populates="positions")
    outcome = relationship("MarketOutcome", back_populates="positions")
    orders = relationship("Order", back_populates="position")

    def __repr__(self) -> str:
        return f"<Position(id={self.id}, market={self.market_id[:20]}..., status={self.status})>"

    @property
    def value(self) -> Decimal:
        """Calculate current position value."""
        price = self.current_price or self.avg_entry_price
        return self.quantity * price

    @property
    def cost_basis(self) -> Decimal:
        """Calculate cost basis."""
        return self.quantity * self.avg_entry_price

    @property
    def pnl_pct(self) -> Decimal:
        """Calculate P&L percentage."""
        if self.cost_basis == 0:
            return Decimal("0")
        return ((self.value - self.cost_basis) / self.cost_basis) * 100

    def calculate_unrealized_pnl(self) -> Decimal:
        """Calculate and update unrealized P&L."""
        if self.current_price is None:
            return Decimal("0")
        self.unrealized_pnl = self.value - self.cost_basis
        return self.unrealized_pnl
