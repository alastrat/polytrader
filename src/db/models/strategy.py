"""Strategy models."""

from decimal import Decimal

from sqlalchemy import Boolean, Column, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class Strategy(BaseModel):
    """Trading strategy configuration."""

    __tablename__ = "strategies"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # momentum, arbitrage, sentiment, etc.
    parameters = Column(JSONB, nullable=False, default=dict)
    allocation_pct = Column(Numeric(5, 2), nullable=False)
    is_active = Column(Boolean, default=True)
    performance_score = Column(Numeric(10, 4), default=Decimal("0"))

    # Relationships
    bot = relationship("BotConfig", back_populates="strategies")
    versions = relationship(
        "StrategyVersion", back_populates="strategy", cascade="all, delete-orphan"
    )
    positions = relationship("Position", back_populates="strategy")
    orders = relationship("Order", back_populates="strategy")
    signals = relationship(
        "Signal", back_populates="strategy", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Strategy(id={self.id}, name={self.name}, type={self.type})>"


class StrategyVersion(BaseModel):
    """Strategy version for tracking parameter changes."""

    __tablename__ = "strategy_versions"

    strategy_id = Column(
        UUID(as_uuid=True), ForeignKey("strategies.id"), nullable=False
    )
    version = Column(Integer, nullable=False)
    parameters = Column(JSONB, nullable=False)

    # Backtest results
    backtest_sharpe = Column(Numeric(10, 4), nullable=True)
    backtest_return = Column(Numeric(10, 4), nullable=True)
    backtest_max_dd = Column(Numeric(10, 4), nullable=True)

    promoted_to_live = Column(Boolean, default=False)

    # Relationships
    strategy = relationship("Strategy", back_populates="versions")

    def __repr__(self) -> str:
        return f"<StrategyVersion(strategy_id={self.strategy_id}, v={self.version})>"
