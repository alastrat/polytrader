"""Bot management endpoints."""

from decimal import Decimal
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db
from src.db.models import BotConfig, User

router = APIRouter()


class BotCreate(BaseModel):
    """Request model for creating a bot."""

    name: str = Field(..., min_length=1, max_length=100)
    initial_capital: Decimal = Field(..., gt=0)
    wallet_address: str = Field(..., min_length=42, max_length=42)
    mode: str = Field(default="paper", pattern="^(paper|live)$")
    max_drawdown_pct: Decimal = Field(default=Decimal("20"), ge=1, le=50)
    profit_withdrawal_pct: Decimal = Field(default=Decimal("50"), ge=0, le=100)


class BotUpdate(BaseModel):
    """Request model for updating a bot."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    mode: Optional[str] = Field(None, pattern="^(paper|live)$")
    max_drawdown_pct: Optional[Decimal] = Field(None, ge=1, le=50)
    profit_withdrawal_pct: Optional[Decimal] = Field(None, ge=0, le=100)
    is_active: Optional[bool] = None


class BotResponse(BaseModel):
    """Response model for bot data."""

    id: UUID
    name: str
    initial_capital: Decimal
    current_capital: Decimal
    mode: str
    is_active: bool
    max_drawdown_pct: Decimal
    profit_withdrawal_pct: Decimal
    pnl: Decimal
    pnl_pct: Decimal

    class Config:
        from_attributes = True


@router.get("")
async def list_bots(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 20,
) -> list[dict]:
    """List all bots."""
    result = await db.execute(
        select(BotConfig).offset(skip).limit(limit)
    )
    bots = result.scalars().all()

    return [
        {
            "id": str(bot.id),
            "name": bot.name,
            "initial_capital": str(bot.initial_capital),
            "current_capital": str(bot.current_capital),
            "mode": bot.mode,
            "is_active": bot.is_active,
            "pnl": str(bot.pnl),
            "pnl_pct": str(bot.pnl_pct),
        }
        for bot in bots
    ]


@router.get("/{bot_id}")
async def get_bot(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get a specific bot by ID."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    return {
        "id": str(bot.id),
        "name": bot.name,
        "initial_capital": str(bot.initial_capital),
        "current_capital": str(bot.current_capital),
        "mode": bot.mode,
        "is_active": bot.is_active,
        "max_drawdown_pct": str(bot.max_drawdown_pct),
        "profit_withdrawal_pct": str(bot.profit_withdrawal_pct),
        "pnl": str(bot.pnl),
        "pnl_pct": str(bot.pnl_pct),
        "created_at": bot.created_at.isoformat(),
        "updated_at": bot.updated_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_bot(
    data: BotCreate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Create a new trading bot."""
    # Get or create user
    result = await db.execute(
        select(User).where(User.wallet_address == data.wallet_address)
    )
    user = result.scalar_one_or_none()

    if not user:
        user = User(wallet_address=data.wallet_address)
        db.add(user)
        await db.flush()

    # Create bot
    bot = BotConfig(
        user_id=user.id,
        name=data.name,
        initial_capital=data.initial_capital,
        current_capital=data.initial_capital,
        mode=data.mode,
        max_drawdown_pct=data.max_drawdown_pct,
        profit_withdrawal_pct=data.profit_withdrawal_pct,
        is_active=False,
    )
    db.add(bot)
    await db.flush()

    return {
        "id": str(bot.id),
        "name": bot.name,
        "initial_capital": str(bot.initial_capital),
        "mode": bot.mode,
        "is_active": bot.is_active,
        "message": "Bot created successfully",
    }


@router.patch("/{bot_id}")
async def update_bot(
    bot_id: UUID,
    data: BotUpdate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update bot configuration."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(bot, field, value)

    await db.flush()

    return {
        "id": str(bot.id),
        "name": bot.name,
        "mode": bot.mode,
        "is_active": bot.is_active,
        "message": "Bot updated successfully",
    }


@router.delete("/{bot_id}")
async def delete_bot(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    if bot.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete an active bot. Stop it first.",
        )

    await db.delete(bot)

    return {"message": "Bot deleted successfully"}


@router.post("/{bot_id}/start")
async def start_bot(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Start a trading bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    if bot.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bot is already active",
        )

    bot.is_active = True
    await db.flush()

    # TODO: Trigger actual bot start via task queue

    return {
        "id": str(bot.id),
        "is_active": bot.is_active,
        "message": "Bot started successfully",
    }


@router.post("/{bot_id}/stop")
async def stop_bot(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Stop a trading bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    if not bot.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bot is not active",
        )

    bot.is_active = False
    await db.flush()

    # TODO: Trigger actual bot stop via task queue

    return {
        "id": str(bot.id),
        "is_active": bot.is_active,
        "message": "Bot stopped successfully",
    }


@router.post("/{bot_id}/pause")
async def pause_bot(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Pause trading (keep monitoring but don't trade)."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    # TODO: Implement pause logic via orchestrator

    return {
        "id": str(bot.id),
        "message": "Bot paused",
    }
