"""Market data endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db
from src.db.models import Market, MarketOutcome
from src.integrations.polymarket import PolymarketClient
from src.config import settings

router = APIRouter()


@router.get("")
async def list_markets(
    db: AsyncSession = Depends(get_db),
    category: Optional[str] = None,
    active_only: bool = True,
    skip: int = 0,
    limit: int = Query(default=20, le=100),
) -> list[dict]:
    """List cached markets."""
    query = select(Market)

    if category:
        query = query.where(Market.category == category)

    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    markets = result.scalars().all()

    return [
        {
            "id": m.id,
            "question": m.question,
            "category": m.category,
            "end_date": m.end_date.isoformat() if m.end_date else None,
            "volume_24h": str(m.volume_24h) if m.volume_24h else "0",
            "liquidity": str(m.liquidity) if m.liquidity else "0",
            "outcomes": [
                {
                    "id": o.id,
                    "name": o.name,
                    "price": str(o.current_price) if o.current_price else "0.5",
                }
                for o in m.outcomes
            ],
        }
        for m in markets
    ]


@router.get("/sync")
async def sync_markets(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, le=200),
) -> dict:
    """Sync markets from Polymarket API."""
    if not settings.wallet_private_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wallet not configured",
        )

    client = PolymarketClient()
    synced = 0
    cursor = None

    try:
        while synced < limit:
            result = await client.get_markets(next_cursor=cursor, active_only=True)
            markets_data = result.get("data", [])

            if not markets_data:
                break

            for m in markets_data:
                # Check if market exists
                existing = await db.execute(
                    select(Market).where(Market.id == m.get("condition_id"))
                )
                market = existing.scalar_one_or_none()

                if not market:
                    market = Market(
                        id=m.get("condition_id"),
                        question=m.get("question", ""),
                        description=m.get("description"),
                        end_date=m.get("end_date_iso"),
                        category=m.get("category"),
                        tags=m.get("tags", []),
                        volume_24h=m.get("volume_24h", 0),
                        liquidity=m.get("liquidity", 0),
                        extra_data=m,
                    )
                    db.add(market)

                    # Add outcomes
                    for token in m.get("tokens", []):
                        outcome = MarketOutcome(
                            id=token.get("token_id"),
                            market_id=market.id,
                            name=token.get("outcome", ""),
                            current_price=token.get("price"),
                        )
                        db.add(outcome)

                    synced += 1

                if synced >= limit:
                    break

            cursor = result.get("next_cursor")
            if not cursor:
                break

        await db.flush()

        return {
            "synced": synced,
            "message": f"Synced {synced} markets",
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/{market_id}")
async def get_market(
    market_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get a specific market."""
    result = await db.execute(
        select(Market).where(Market.id == market_id)
    )
    market = result.scalar_one_or_none()

    if not market:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Market not found",
        )

    return {
        "id": market.id,
        "question": market.question,
        "description": market.description,
        "category": market.category,
        "tags": market.tags,
        "end_date": market.end_date.isoformat() if market.end_date else None,
        "volume_24h": str(market.volume_24h),
        "liquidity": str(market.liquidity),
        "outcomes": [
            {
                "id": o.id,
                "name": o.name,
                "price": str(o.current_price) if o.current_price else "0.5",
            }
            for o in market.outcomes
        ],
        "extra_data": market.extra_data,
    }


@router.get("/{market_id}/orderbook")
async def get_market_orderbook(
    market_id: str,
    outcome_index: int = 0,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current orderbook for a market outcome."""
    result = await db.execute(
        select(Market).where(Market.id == market_id)
    )
    market = result.scalar_one_or_none()

    if not market:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Market not found",
        )

    if not market.outcomes or outcome_index >= len(market.outcomes):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid outcome index",
        )

    outcome = market.outcomes[outcome_index]

    if not settings.wallet_private_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wallet not configured",
        )

    client = PolymarketClient()
    orderbook = await client.get_orderbook(outcome.id)

    return {
        "market_id": market_id,
        "outcome_id": outcome.id,
        "outcome_name": outcome.name,
        "orderbook": orderbook,
    }


@router.get("/{market_id}/price")
async def get_market_price(
    market_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current prices for all outcomes in a market."""
    result = await db.execute(
        select(Market).where(Market.id == market_id)
    )
    market = result.scalar_one_or_none()

    if not market:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Market not found",
        )

    if not settings.wallet_private_key:
        # Return cached prices
        return {
            "market_id": market_id,
            "prices": [
                {
                    "outcome_id": o.id,
                    "name": o.name,
                    "price": str(o.current_price) if o.current_price else "0.5",
                    "source": "cached",
                }
                for o in market.outcomes
            ],
        }

    client = PolymarketClient()
    prices = []

    for outcome in market.outcomes:
        try:
            spread = await client.get_spread(outcome.id)
            prices.append({
                "outcome_id": outcome.id,
                "name": outcome.name,
                "bid": str(spread["bid"]),
                "ask": str(spread["ask"]),
                "mid": str(spread["mid"]),
                "spread": str(spread["spread"]),
                "source": "live",
            })
        except Exception:
            prices.append({
                "outcome_id": outcome.id,
                "name": outcome.name,
                "price": str(outcome.current_price) if outcome.current_price else "0.5",
                "source": "cached",
            })

    return {
        "market_id": market_id,
        "prices": prices,
    }
