"""Profit and loss tracking."""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import DailySnapshot, Position, Order

logger = logging.getLogger(__name__)


class ProfitTracker:
    """
    Track profit and loss for a trading bot.

    Calculates realized and unrealized P&L, win rates,
    and other performance metrics.
    """

    def __init__(self, bot_id: UUID, db_session: AsyncSession):
        """
        Initialize profit tracker.

        Args:
            bot_id: Bot identifier
            db_session: Database session
        """
        self.bot_id = bot_id
        self.db = db_session

    async def calculate_daily_pnl(
        self, date: Optional[datetime] = None
    ) -> dict[str, Any]:
        """
        Calculate P&L for a specific day.

        Args:
            date: Date to calculate P&L for (default: today)

        Returns:
            Dictionary with P&L breakdown
        """
        if date is None:
            date = datetime.utcnow()

        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        # Get closed positions for the day
        result = await self.db.execute(
            select(Position).where(
                Position.bot_id == self.bot_id,
                Position.status == "closed",
                Position.closed_at >= start_of_day,
                Position.closed_at < end_of_day,
            )
        )
        closed_positions = result.scalars().all()

        # Calculate realized P&L
        realized_pnl = Decimal("0")
        winning_trades = 0
        losing_trades = 0

        for pos in closed_positions:
            if pos.unrealized_pnl:
                realized_pnl += pos.unrealized_pnl
                if pos.unrealized_pnl > 0:
                    winning_trades += 1
                else:
                    losing_trades += 1

        # Get open positions for unrealized P&L
        result = await self.db.execute(
            select(Position).where(
                Position.bot_id == self.bot_id,
                Position.status == "open",
            )
        )
        open_positions = result.scalars().all()

        unrealized_pnl = sum(
            pos.unrealized_pnl or Decimal("0") for pos in open_positions
        )

        total_trades = winning_trades + losing_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0

        return {
            "date": date.date().isoformat(),
            "realized_pnl": realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "total_pnl": realized_pnl + unrealized_pnl,
            "num_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": win_rate,
        }

    async def calculate_weekly_pnl(
        self, end_date: Optional[datetime] = None
    ) -> dict[str, Any]:
        """
        Calculate P&L for the past week.

        Args:
            end_date: End date of the week (default: now)

        Returns:
            Dictionary with weekly P&L summary
        """
        if end_date is None:
            end_date = datetime.utcnow()

        start_date = end_date - timedelta(days=7)

        # Get snapshots for start and end
        start_snapshot = await self._get_closest_snapshot(start_date)
        end_snapshot = await self._get_closest_snapshot(end_date)

        if not start_snapshot or not end_snapshot:
            return {
                "error": "Insufficient snapshot data",
                "period_start": start_date.isoformat(),
                "period_end": end_date.isoformat(),
            }

        starting_capital = Decimal(str(start_snapshot.ending_capital or 0))
        ending_capital = Decimal(str(end_snapshot.ending_capital or 0))

        gross_profit = ending_capital - starting_capital

        # Calculate return percentage
        return_pct = (
            (gross_profit / starting_capital * 100)
            if starting_capital > 0
            else Decimal("0")
        )

        # Get trade statistics
        result = await self.db.execute(
            select(Position).where(
                Position.bot_id == self.bot_id,
                Position.status == "closed",
                Position.closed_at >= start_date,
                Position.closed_at <= end_date,
            )
        )
        closed_positions = result.scalars().all()

        winning = sum(1 for p in closed_positions if (p.unrealized_pnl or 0) > 0)
        total = len(closed_positions)
        win_rate = winning / total if total > 0 else 0

        return {
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "starting_capital": starting_capital,
            "ending_capital": ending_capital,
            "gross_profit": gross_profit,
            "return_pct": return_pct,
            "num_trades": total,
            "win_rate": win_rate,
            "is_profitable": gross_profit > 0,
        }

    async def calculate_all_time_pnl(self) -> dict[str, Any]:
        """
        Calculate all-time P&L since inception.

        Returns:
            Dictionary with all-time P&L summary
        """
        # Get first snapshot (initial capital)
        result = await self.db.execute(
            select(DailySnapshot)
            .where(DailySnapshot.bot_id == self.bot_id)
            .order_by(DailySnapshot.snapshot_date.asc())
            .limit(1)
        )
        first_snapshot = result.scalar_one_or_none()

        # Get latest snapshot
        result = await self.db.execute(
            select(DailySnapshot)
            .where(DailySnapshot.bot_id == self.bot_id)
            .order_by(DailySnapshot.snapshot_date.desc())
            .limit(1)
        )
        latest_snapshot = result.scalar_one_or_none()

        if not first_snapshot or not latest_snapshot:
            return {"error": "No snapshot data available"}

        initial_capital = Decimal(str(first_snapshot.starting_capital or 0))
        current_capital = Decimal(str(latest_snapshot.ending_capital or 0))

        total_profit = current_capital - initial_capital
        total_return_pct = (
            (total_profit / initial_capital * 100)
            if initial_capital > 0
            else Decimal("0")
        )

        # Get all-time trade statistics
        result = await self.db.execute(
            select(
                func.count(Position.id).label("total"),
                func.sum(
                    func.case(
                        (Position.unrealized_pnl > 0, 1),
                        else_=0,
                    )
                ).label("wins"),
            ).where(
                Position.bot_id == self.bot_id,
                Position.status == "closed",
            )
        )
        stats = result.one()

        total_trades = stats.total or 0
        winning_trades = stats.wins or 0
        win_rate = winning_trades / total_trades if total_trades > 0 else 0

        return {
            "initial_capital": initial_capital,
            "current_capital": current_capital,
            "total_profit": total_profit,
            "total_return_pct": total_return_pct,
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "win_rate": win_rate,
            "days_active": (
                latest_snapshot.snapshot_date - first_snapshot.snapshot_date
            ).days,
        }

    async def create_daily_snapshot(
        self,
        starting_capital: Decimal,
        ending_capital: Decimal,
        positions_data: list[dict[str, Any]],
    ) -> DailySnapshot:
        """
        Create a daily snapshot of portfolio state.

        Args:
            starting_capital: Capital at start of day
            ending_capital: Capital at end of day
            positions_data: Snapshot of current positions

        Returns:
            Created snapshot record
        """
        today = datetime.utcnow().date()

        # Calculate daily metrics
        total_pnl = ending_capital - starting_capital
        realized_pnl = Decimal("0")
        unrealized_pnl = Decimal("0")

        for pos in positions_data:
            if pos.get("status") == "closed":
                realized_pnl += Decimal(str(pos.get("pnl", 0)))
            else:
                unrealized_pnl += Decimal(str(pos.get("unrealized_pnl", 0)))

        snapshot = DailySnapshot(
            bot_id=self.bot_id,
            snapshot_date=today,
            starting_capital=starting_capital,
            ending_capital=ending_capital,
            total_pnl=total_pnl,
            realized_pnl=realized_pnl,
            unrealized_pnl=unrealized_pnl,
            num_trades=len([p for p in positions_data if p.get("status") == "closed"]),
            positions_snapshot=positions_data,
        )

        self.db.add(snapshot)
        await self.db.flush()

        logger.info(f"Created daily snapshot for bot {self.bot_id}: {today}")
        return snapshot

    async def _get_closest_snapshot(
        self, target_date: datetime
    ) -> Optional[DailySnapshot]:
        """Get the snapshot closest to target date."""
        result = await self.db.execute(
            select(DailySnapshot)
            .where(
                DailySnapshot.bot_id == self.bot_id,
                DailySnapshot.snapshot_date <= target_date.date(),
            )
            .order_by(DailySnapshot.snapshot_date.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
