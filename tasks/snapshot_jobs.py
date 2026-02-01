"""Daily snapshot tasks."""

import asyncio
import logging
from typing import Any

from tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run async function in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="tasks.snapshot_jobs.create_daily_snapshots")
def create_daily_snapshots() -> dict[str, Any]:
    """
    Create daily snapshots for all bots.

    Runs at midnight UTC.
    """
    return run_async(_create_daily_snapshots())


async def _create_daily_snapshots() -> dict[str, Any]:
    """Async implementation of daily snapshot creation."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import BotConfig, Position, DailySnapshot
    from src.profit.tracker import ProfitTracker

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(BotConfig))
            bots = result.scalars().all()

            snapshots_created = 0

            for bot in bots:
                # Get current positions
                result = await db.execute(
                    select(Position).where(
                        Position.bot_id == bot.id,
                        Position.status == "open",
                    )
                )
                positions = result.scalars().all()

                positions_data = [
                    {
                        "id": str(p.id),
                        "market_id": p.market_id,
                        "outcome_id": p.outcome_id,
                        "side": p.side,
                        "quantity": str(p.quantity),
                        "avg_entry_price": str(p.avg_entry_price),
                        "current_price": str(p.current_price) if p.current_price else None,
                        "unrealized_pnl": str(p.unrealized_pnl) if p.unrealized_pnl else "0",
                        "status": p.status,
                    }
                    for p in positions
                ]

                # Create snapshot
                tracker = ProfitTracker(bot.id, db)
                await tracker.create_daily_snapshot(
                    starting_capital=bot.current_capital,
                    ending_capital=bot.current_capital,
                    positions_data=positions_data,
                )

                snapshots_created += 1

            await db.commit()

            logger.info(f"Created daily snapshots for {snapshots_created} bots")
            return {
                "snapshots_created": snapshots_created,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Daily snapshot creation failed: {e}")
            await db.rollback()
            return {"error": str(e)}


@celery_app.task(name="tasks.snapshot_jobs.cleanup_old_data")
def cleanup_old_data(days_to_keep: int = 90) -> dict[str, Any]:
    """
    Clean up old data to manage database size.

    Removes:
    - Signals older than specified days
    - Audit logs older than specified days
    """
    return run_async(_cleanup_old_data(days_to_keep))


async def _cleanup_old_data(days_to_keep: int) -> dict[str, Any]:
    """Async implementation of data cleanup."""
    from datetime import datetime, timedelta
    from sqlalchemy import delete
    from src.db.session import AsyncSessionLocal
    from src.db.models import Signal, AuditLog

    cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)

    async with AsyncSessionLocal() as db:
        try:
            # Delete old signals
            result = await db.execute(
                delete(Signal).where(Signal.created_at < cutoff_date)
            )
            signals_deleted = result.rowcount

            # Delete old audit logs
            result = await db.execute(
                delete(AuditLog).where(AuditLog.created_at < cutoff_date)
            )
            audit_deleted = result.rowcount

            await db.commit()

            logger.info(
                f"Cleanup: deleted {signals_deleted} signals, "
                f"{audit_deleted} audit logs"
            )

            return {
                "signals_deleted": signals_deleted,
                "audit_logs_deleted": audit_deleted,
                "cutoff_date": cutoff_date.isoformat(),
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Data cleanup failed: {e}")
            await db.rollback()
            return {"error": str(e)}
