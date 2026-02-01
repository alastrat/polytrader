"""Strategy management endpoints."""

from decimal import Decimal
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db
from src.db.models import Strategy, BotConfig
from src.strategies.registry import StrategyRegistry

router = APIRouter()


class StrategyCreate(BaseModel):
    """Request model for creating a strategy."""

    bot_id: UUID
    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., min_length=1, max_length=50)
    parameters: dict = Field(default_factory=dict)
    allocation_pct: Decimal = Field(..., gt=0, le=100)


class StrategyUpdate(BaseModel):
    """Request model for updating a strategy."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    parameters: Optional[dict] = None
    allocation_pct: Optional[Decimal] = Field(None, gt=0, le=100)
    is_active: Optional[bool] = None


@router.get("/types")
async def list_strategy_types() -> list[dict]:
    """List available strategy types."""
    types = StrategyRegistry.list_types()

    return [
        StrategyRegistry.get_type_info(t) or {"type": t}
        for t in types
    ]


@router.get("")
async def list_strategies(
    bot_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """List strategies, optionally filtered by bot."""
    query = select(Strategy)
    if bot_id:
        query = query.where(Strategy.bot_id == bot_id)

    result = await db.execute(query)
    strategies = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "bot_id": str(s.bot_id),
            "name": s.name,
            "type": s.type,
            "parameters": s.parameters,
            "allocation_pct": str(s.allocation_pct),
            "is_active": s.is_active,
            "performance_score": str(s.performance_score),
        }
        for s in strategies
    ]


@router.get("/{strategy_id}")
async def get_strategy(
    strategy_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get a specific strategy."""
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy not found",
        )

    return {
        "id": str(strategy.id),
        "bot_id": str(strategy.bot_id),
        "name": strategy.name,
        "type": strategy.type,
        "parameters": strategy.parameters,
        "allocation_pct": str(strategy.allocation_pct),
        "is_active": strategy.is_active,
        "performance_score": str(strategy.performance_score),
        "created_at": strategy.created_at.isoformat(),
        "updated_at": strategy.updated_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_strategy(
    data: StrategyCreate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Create a new strategy for a bot."""
    # Verify bot exists
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == data.bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    # Verify strategy type exists
    if not StrategyRegistry.get_strategy_class(data.type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown strategy type: {data.type}",
        )

    # Check total allocation doesn't exceed 100%
    result = await db.execute(
        select(Strategy).where(
            Strategy.bot_id == data.bot_id,
            Strategy.is_active == True,  # noqa: E712
        )
    )
    existing = result.scalars().all()
    total_allocation = sum(s.allocation_pct for s in existing) + data.allocation_pct

    if total_allocation > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Total allocation would exceed 100% ({total_allocation}%)",
        )

    # Create strategy
    strategy = Strategy(
        bot_id=data.bot_id,
        name=data.name,
        type=data.type,
        parameters=data.parameters,
        allocation_pct=data.allocation_pct,
        is_active=True,
    )
    db.add(strategy)
    await db.flush()

    return {
        "id": str(strategy.id),
        "name": strategy.name,
        "type": strategy.type,
        "allocation_pct": str(strategy.allocation_pct),
        "message": "Strategy created successfully",
    }


@router.patch("/{strategy_id}")
async def update_strategy(
    strategy_id: UUID,
    data: StrategyUpdate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update a strategy."""
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(strategy, field, value)

    await db.flush()

    return {
        "id": str(strategy.id),
        "name": strategy.name,
        "message": "Strategy updated successfully",
    }


@router.delete("/{strategy_id}")
async def delete_strategy(
    strategy_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a strategy."""
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy not found",
        )

    await db.delete(strategy)

    return {"message": "Strategy deleted successfully"}
