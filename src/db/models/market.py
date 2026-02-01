"""Market and outcome models."""

from sqlalchemy import Column, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import relationship

from src.db.session import Base
from src.db.models.base import TimestampMixin


class Market(Base, TimestampMixin):
    """Polymarket prediction market."""

    __tablename__ = "markets"

    # Use Polymarket's condition_id as primary key
    id = Column(String(100), primary_key=True)
    question = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    end_date = Column(DateTime(timezone=True), nullable=True)
    category = Column(String(50), nullable=True, index=True)
    tags = Column(ARRAY(String), default=list)

    # Market metrics
    volume_24h = Column(Numeric(20, 6), default=0)
    liquidity = Column(Numeric(20, 6), default=0)

    # Additional data
    extra_data = Column(JSONB, default=dict)

    # Relationships
    outcomes = relationship(
        "MarketOutcome", back_populates="market", cascade="all, delete-orphan"
    )
    positions = relationship("Position", back_populates="market")
    orders = relationship("Order", back_populates="market")
    signals = relationship("Signal", back_populates="market")

    def __repr__(self) -> str:
        return f"<Market(id={self.id[:20]}..., question={self.question[:50]}...)>"


class MarketOutcome(Base, TimestampMixin):
    """Market outcome (Yes/No token)."""

    __tablename__ = "market_outcomes"

    # Use Polymarket's token_id as primary key
    id = Column(String(100), primary_key=True)
    market_id = Column(String(100), ForeignKey("markets.id"), nullable=False)
    name = Column(String(200), nullable=False)
    current_price = Column(Numeric(10, 6), nullable=True)

    # Relationships
    market = relationship("Market", back_populates="outcomes")
    positions = relationship("Position", back_populates="outcome")
    orders = relationship("Order", back_populates="outcome")
    signals = relationship("Signal", back_populates="outcome")

    def __repr__(self) -> str:
        return f"<MarketOutcome(id={self.id[:20]}..., name={self.name})>"
