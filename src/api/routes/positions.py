"""Position management endpoints."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db
from src.db.models import Position, Order

router = APIRouter()


@router.get("")
async def list_positions(
    bot_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> list[dict]:
    """List positions, optionally filtered by bot and status."""
    query = select(Position)

    if bot_id:
        query = query.where(Position.bot_id == bot_id)

    if status_filter:
        query = query.where(Position.status == status_filter)

    query = query.order_by(Position.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    positions = result.scalars().all()

    return [
        {
            "id": str(p.id),
            "bot_id": str(p.bot_id),
            "strategy_id": str(p.strategy_id) if p.strategy_id else None,
            "market_id": p.market_id,
            "outcome_id": p.outcome_id,
            "side": p.side,
            "quantity": str(p.quantity),
            "avg_entry_price": str(p.avg_entry_price),
            "current_price": str(p.current_price) if p.current_price else None,
            "unrealized_pnl": str(p.unrealized_pnl) if p.unrealized_pnl else "0",
            "status": p.status,
            "close_reason": p.close_reason,
            "created_at": p.created_at.isoformat(),
            "closed_at": p.closed_at.isoformat() if p.closed_at else None,
        }
        for p in positions
    ]


@router.get("/{position_id}")
async def get_position(
    position_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get a specific position."""
    result = await db.execute(
        select(Position).where(Position.id == position_id)
    )
    position = result.scalar_one_or_none()

    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Position not found",
        )

    # Get related orders
    orders_result = await db.execute(
        select(Order)
        .where(Order.position_id == position_id)
        .order_by(Order.created_at.desc())
    )
    orders = orders_result.scalars().all()

    return {
        "id": str(position.id),
        "bot_id": str(position.bot_id),
        "strategy_id": str(position.strategy_id) if position.strategy_id else None,
        "market_id": position.market_id,
        "outcome_id": position.outcome_id,
        "side": position.side,
        "quantity": str(position.quantity),
        "avg_entry_price": str(position.avg_entry_price),
        "current_price": str(position.current_price) if position.current_price else None,
        "unrealized_pnl": str(position.unrealized_pnl) if position.unrealized_pnl else "0",
        "value": str(position.value),
        "cost_basis": str(position.cost_basis),
        "pnl_pct": str(position.pnl_pct),
        "status": position.status,
        "close_reason": position.close_reason,
        "created_at": position.created_at.isoformat(),
        "closed_at": position.closed_at.isoformat() if position.closed_at else None,
        "orders": [
            {
                "id": str(o.id),
                "type": o.type,
                "side": o.side,
                "quantity": str(o.quantity),
                "price": str(o.price) if o.price else None,
                "filled_quantity": str(o.filled_quantity),
                "status": o.status,
                "created_at": o.created_at.isoformat(),
            }
            for o in orders
        ],
    }


@router.get("/orders")
async def list_orders(
    bot_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> list[dict]:
    """List orders, optionally filtered by bot and status."""
    query = select(Order)

    if bot_id:
        query = query.where(Order.bot_id == bot_id)

    if status_filter:
        query = query.where(Order.status == status_filter)

    query = query.order_by(Order.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    orders = result.scalars().all()

    return [
        {
            "id": str(o.id),
            "bot_id": str(o.bot_id),
            "strategy_id": str(o.strategy_id) if o.strategy_id else None,
            "position_id": str(o.position_id) if o.position_id else None,
            "market_id": o.market_id,
            "outcome_id": o.outcome_id,
            "polymarket_order_id": o.polymarket_order_id,
            "type": o.type,
            "side": o.side,
            "quantity": str(o.quantity),
            "price": str(o.price) if o.price else None,
            "filled_quantity": str(o.filled_quantity),
            "avg_fill_price": str(o.avg_fill_price) if o.avg_fill_price else None,
            "status": o.status,
            "tx_hash": o.tx_hash,
            "error_message": o.error_message,
            "created_at": o.created_at.isoformat(),
        }
        for o in orders
    ]
