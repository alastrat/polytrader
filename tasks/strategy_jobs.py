"""Strategy execution tasks."""

import asyncio
import logging
from typing import Any
from uuid import UUID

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


@celery_app.task(name="tasks.strategy_jobs.generate_all_signals")
def generate_all_signals() -> dict[str, Any]:
    """
    Generate trading signals for all active bots.
    """
    return run_async(_generate_all_signals())


async def _generate_all_signals() -> dict[str, Any]:
    """Async implementation of signal generation."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import BotConfig, Strategy

    async with AsyncSessionLocal() as db:
        try:
            # Get active bots
            result = await db.execute(
                select(BotConfig).where(BotConfig.is_active == True)  # noqa: E712
            )
            bots = result.scalars().all()

            total_signals = 0

            for bot in bots:
                # Get active strategies
                result = await db.execute(
                    select(Strategy).where(
                        Strategy.bot_id == bot.id,
                        Strategy.is_active == True,  # noqa: E712
                    )
                )
                strategies = result.scalars().all()

                for strategy in strategies:
                    # Queue individual signal generation
                    generate_strategy_signals.delay(
                        str(bot.id),
                        str(strategy.id),
                    )
                    total_signals += 1

            return {
                "bots_processed": len(bots),
                "strategies_queued": total_signals,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Signal generation failed: {e}")
            return {"error": str(e)}


@celery_app.task(name="tasks.strategy_jobs.generate_strategy_signals")
def generate_strategy_signals(bot_id: str, strategy_id: str) -> dict[str, Any]:
    """
    Generate signals for a specific strategy.
    """
    return run_async(_generate_strategy_signals(UUID(bot_id), UUID(strategy_id)))


async def _generate_strategy_signals(
    bot_id: UUID, strategy_id: UUID
) -> dict[str, Any]:
    """Async implementation of strategy signal generation."""
    from datetime import datetime
    from decimal import Decimal
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import Strategy, Market, Position, Signal as SignalModel
    from src.strategies.registry import StrategyRegistry
    from src.strategies.base import StrategyContext

    async with AsyncSessionLocal() as db:
        try:
            # Get strategy
            result = await db.execute(
                select(Strategy).where(Strategy.id == strategy_id)
            )
            strategy_record = result.scalar_one_or_none()

            if not strategy_record:
                return {"error": "Strategy not found"}

            # Create strategy instance
            strategy = StrategyRegistry.create_instance(
                strategy_type=strategy_record.type,
                strategy_id=strategy_id,
                parameters=strategy_record.parameters,
                allocation_pct=strategy_record.allocation_pct,
            )

            if not strategy:
                return {"error": f"Unknown strategy type: {strategy_record.type}"}

            await strategy.initialize()

            # Get current positions
            result = await db.execute(
                select(Position).where(
                    Position.bot_id == bot_id,
                    Position.status == "open",
                )
            )
            positions = result.scalars().all()
            current_positions = [p.to_dict() for p in positions]

            # Get market data (simplified - in production would be more comprehensive)
            result = await db.execute(select(Market).limit(20))
            markets = result.scalars().all()

            market_data = {}
            for m in markets:
                market_data[m.id] = {
                    "id": m.id,
                    "question": m.question,
                    "outcomes": [
                        {
                            "id": o.id,
                            "name": o.name,
                            "price": float(o.current_price) if o.current_price else 0.5,
                        }
                        for o in m.outcomes
                    ],
                    "volume_24h": float(m.volume_24h) if m.volume_24h else 0,
                }

            # Create context
            context = StrategyContext(
                current_capital=Decimal("100"),  # Would come from bot config
                current_positions=current_positions,
                market_data=market_data,
                historical_data={},  # Would be populated from time-series data
                news_data=[],
                timestamp=datetime.utcnow(),
            )

            # Generate signals
            signals = await strategy.generate_signals(context)

            # Save signals to database
            for signal in signals:
                signal_record = SignalModel(
                    strategy_id=strategy_id,
                    market_id=signal.market_id,
                    outcome_id=signal.outcome_id,
                    signal_type=signal.signal_type,
                    direction=signal.direction,
                    strength=signal.strength,
                    predicted_prob=signal.predicted_prob,
                    confidence=signal.confidence,
                    reasoning=signal.reasoning,
                    executed=False,
                )
                db.add(signal_record)

            await db.commit()

            logger.info(
                f"Generated {len(signals)} signals for strategy {strategy_id}"
            )
            return {
                "signals_generated": len(signals),
                "strategy_id": str(strategy_id),
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Strategy signal generation failed: {e}")
            await db.rollback()
            return {"error": str(e)}


@celery_app.task(name="tasks.strategy_jobs.check_exit_conditions")
def check_exit_conditions() -> dict[str, Any]:
    """
    Check exit conditions for all open positions.
    """
    return run_async(_check_exit_conditions())


async def _check_exit_conditions() -> dict[str, Any]:
    """Async implementation of exit condition checking."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import Position

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(
                select(Position).where(Position.status == "open")
            )
            positions = result.scalars().all()

            checked = 0
            exits_triggered = 0

            for position in positions:
                # Check position-level exit conditions
                # (stop loss, take profit based on current price vs entry)
                if position.current_price and position.avg_entry_price:
                    pnl_pct = (
                        (position.current_price - position.avg_entry_price)
                        / position.avg_entry_price
                    )

                    # Simple stop loss at -15%
                    if pnl_pct < -0.15:
                        # Would trigger exit order here
                        exits_triggered += 1

                    # Simple take profit at +30%
                    if pnl_pct > 0.30:
                        exits_triggered += 1

                checked += 1

            return {
                "positions_checked": checked,
                "exits_triggered": exits_triggered,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Exit condition check failed: {e}")
            return {"error": str(e)}
