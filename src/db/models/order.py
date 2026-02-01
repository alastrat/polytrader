"""Order model."""

from decimal import Decimal

from sqlalchemy import Column, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class Order(BaseModel):
    """Trading order."""

    __tablename__ = "orders"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)
    strategy_id = Column(UUID(as_uuid=True), ForeignKey("strategies.id"), nullable=True)
    position_id = Column(UUID(as_uuid=True), ForeignKey("positions.id"), nullable=True)
    market_id = Column(String(100), ForeignKey("markets.id"), nullable=False)
    outcome_id = Column(String(100), ForeignKey("market_outcomes.id"), nullable=False)

    # Polymarket reference
    polymarket_order_id = Column(String(100), nullable=True, index=True)

    # Order details
    type = Column(String(20), nullable=False)  # market, limit
    side = Column(String(10), nullable=False)  # buy, sell
    quantity = Column(Numeric(20, 6), nullable=False)
    price = Column(Numeric(10, 6), nullable=True)  # for limit orders

    # Fill information
    filled_quantity = Column(Numeric(20, 6), default=Decimal("0"))
    avg_fill_price = Column(Numeric(10, 6), nullable=True)

    # Status
    status = Column(String(20), default="pending")
    # pending, open, filled, partial, cancelled, failed
    tx_hash = Column(String(66), nullable=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    bot = relationship("BotConfig", back_populates="orders")
    strategy = relationship("Strategy", back_populates="orders")
    position = relationship("Position", back_populates="orders")
    market = relationship("Market", back_populates="orders")
    outcome = relationship("MarketOutcome", back_populates="orders")

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, {self.side} {self.quantity} @ {self.price}, status={self.status})>"

    @property
    def is_filled(self) -> bool:
        """Check if order is fully filled."""
        return self.status == "filled"

    @property
    def is_open(self) -> bool:
        """Check if order is still open."""
        return self.status in ("pending", "open", "partial")

    @property
    def fill_pct(self) -> Decimal:
        """Calculate fill percentage."""
        if self.quantity == 0:
            return Decimal("0")
        return (self.filled_quantity / self.quantity) * 100

    @property
    def remaining_quantity(self) -> Decimal:
        """Calculate remaining unfilled quantity."""
        return self.quantity - self.filled_quantity
