"""Market data synchronization tasks."""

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


@celery_app.task(name="tasks.market_sync.sync_all_markets")
def sync_all_markets() -> dict[str, Any]:
    """
    Sync market data from Polymarket API.

    Fetches active markets and updates the database.
    """
    return run_async(_sync_all_markets())


async def _sync_all_markets() -> dict[str, Any]:
    """Async implementation of market sync."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import Market, MarketOutcome
    from src.integrations.polymarket import PolymarketClient
    from src.config import settings

    if not settings.wallet_private_key:
        return {"error": "Wallet not configured", "synced": 0}

    async with AsyncSessionLocal() as db:
        try:
            client = PolymarketClient()
            synced = 0
            cursor = None
            max_markets = 100

            while synced < max_markets:
                result = await client.get_markets(next_cursor=cursor, active_only=True)
                markets_data = result.get("data", [])

                if not markets_data:
                    break

                for m in markets_data:
                    market_id = m.get("condition_id")
                    if not market_id:
                        continue

                    # Check if exists
                    existing = await db.execute(
                        select(Market).where(Market.id == market_id)
                    )
                    market = existing.scalar_one_or_none()

                    if not market:
                        market = Market(
                            id=market_id,
                            question=m.get("question", ""),
                            description=m.get("description"),
                            end_date=m.get("end_date_iso"),
                            category=m.get("category"),
                            tags=m.get("tags", []),
                            volume_24h=m.get("volume_24h", 0),
                            liquidity=m.get("liquidity", 0),
                            metadata=m,
                        )
                        db.add(market)

                        for token in m.get("tokens", []):
                            outcome = MarketOutcome(
                                id=token.get("token_id"),
                                market_id=market_id,
                                name=token.get("outcome", ""),
                                current_price=token.get("price"),
                            )
                            db.add(outcome)

                        synced += 1
                    else:
                        # Update existing market
                        market.volume_24h = m.get("volume_24h", market.volume_24h)
                        market.liquidity = m.get("liquidity", market.liquidity)

                cursor = result.get("next_cursor")
                if not cursor:
                    break

            await db.commit()
            logger.info(f"Synced {synced} new markets")
            return {"synced": synced, "status": "success"}

        except Exception as e:
            logger.error(f"Market sync failed: {e}")
            await db.rollback()
            return {"error": str(e), "synced": 0}


@celery_app.task(name="tasks.market_sync.update_prices")
def update_prices() -> dict[str, Any]:
    """
    Update current prices for active markets.
    """
    return run_async(_update_prices())


async def _update_prices() -> dict[str, Any]:
    """Async implementation of price update."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.db.models import Market, MarketOutcome
    from src.integrations.polymarket import PolymarketClient
    from src.config import settings

    if not settings.wallet_private_key:
        return {"error": "Wallet not configured"}

    async with AsyncSessionLocal() as db:
        try:
            client = PolymarketClient()

            # Get markets with positions
            result = await db.execute(
                select(MarketOutcome).limit(50)
            )
            outcomes = result.scalars().all()

            updated = 0
            for outcome in outcomes:
                try:
                    spread = await client.get_spread(outcome.id)
                    outcome.current_price = spread["mid"]
                    updated += 1
                except Exception:
                    continue

            await db.commit()
            return {"updated": updated, "status": "success"}

        except Exception as e:
            logger.error(f"Price update failed: {e}")
            await db.rollback()
            return {"error": str(e)}
