"""Daily snapshot model."""

from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class DailySnapshot(BaseModel):
    """Daily performance snapshot."""

    __tablename__ = "daily_snapshots"

    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)
    snapshot_date = Column(Date, nullable=False, index=True)

    # Capital
    starting_capital = Column(Numeric(20, 6), nullable=True)
    ending_capital = Column(Numeric(20, 6), nullable=True)

    # P&L
    total_pnl = Column(Numeric(20, 6), nullable=True)
    realized_pnl = Column(Numeric(20, 6), nullable=True)
    unrealized_pnl = Column(Numeric(20, 6), nullable=True)

    # Statistics
    num_trades = Column(Integer, default=0)
    win_rate = Column(Numeric(5, 4), nullable=True)
    sharpe_ratio = Column(Numeric(10, 4), nullable=True)
    max_drawdown = Column(Numeric(10, 4), nullable=True)

    # Detailed snapshot
    positions_snapshot = Column(JSONB, default=dict)

    # Relationships
    bot = relationship("BotConfig", back_populates="snapshots")

    def __repr__(self) -> str:
        return f"<DailySnapshot(bot_id={self.bot_id}, date={self.snapshot_date})>"
