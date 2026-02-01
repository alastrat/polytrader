"""Profit calculation and withdrawal tasks."""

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


@celery_app.task(name="tasks.profit_jobs.calculate_weekly_profits")
def calculate_weekly_profits() -> dict[str, Any]:
    """
    Calculate weekly profits for all active bots.

    Runs every Sunday at midnight UTC.
    """
    return run_async(_calculate_weekly_profits())


async def _calculate_weekly_profits() -> dict[str, Any]:
    """Async implementation of weekly profit calculation."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import BotConfig
    from src.profit.tracker import ProfitTracker
    from src.profit.withdrawal import WithdrawalManager

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(
                select(BotConfig).where(BotConfig.is_active == True)  # noqa: E712
            )
            bots = result.scalars().all()

            results = []

            for bot in bots:
                tracker = ProfitTracker(bot.id, db)
                weekly_pnl = await tracker.calculate_weekly_pnl()

                # Calculate withdrawable amount
                manager = WithdrawalManager(bot.id, db)
                withdrawal_calc = await manager.calculate_withdrawable_amount(
                    bot.current_capital, bot.initial_capital
                )

                results.append({
                    "bot_id": str(bot.id),
                    "bot_name": bot.name,
                    "weekly_pnl": weekly_pnl,
                    "withdrawable": str(withdrawal_calc.get("withdrawable", 0)),
                })

            await db.commit()

            logger.info(f"Calculated weekly profits for {len(bots)} bots")
            return {
                "bots_processed": len(bots),
                "results": results,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Weekly profit calculation failed: {e}")
            await db.rollback()
            return {"error": str(e)}


@celery_app.task(name="tasks.profit_jobs.execute_withdrawal")
def execute_withdrawal(bot_id: str) -> dict[str, Any]:
    """
    Execute a profit withdrawal for a specific bot.
    """
    return run_async(_execute_withdrawal(bot_id))


async def _execute_withdrawal(bot_id: str) -> dict[str, Any]:
    """Async implementation of withdrawal execution."""
    from uuid import UUID
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import BotConfig
    from src.profit.withdrawal import WithdrawalManager

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(
                select(BotConfig).where(BotConfig.id == UUID(bot_id))
            )
            bot = result.scalar_one_or_none()

            if not bot:
                return {"error": "Bot not found"}

            manager = WithdrawalManager(UUID(bot_id), db)
            result = await manager.schedule_weekly_withdrawal(
                bot.current_capital, bot.initial_capital
            )

            await db.commit()
            return result

        except Exception as e:
            logger.error(f"Withdrawal execution failed: {e}")
            await db.rollback()
            return {"error": str(e)}
