"""Analytics and performance endpoints."""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db
from src.db.models import BotConfig, DailySnapshot, Position, Withdrawal
from src.profit.tracker import ProfitTracker
from src.profit.withdrawal import WithdrawalManager

router = APIRouter()


@router.get("/bots/{bot_id}/performance")
async def get_bot_performance(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get overall performance metrics for a bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    tracker = ProfitTracker(bot_id, db)
    all_time = await tracker.calculate_all_time_pnl()

    return {
        "bot_id": str(bot_id),
        "name": bot.name,
        "initial_capital": str(bot.initial_capital),
        "current_capital": str(bot.current_capital),
        "total_pnl": str(bot.pnl),
        "total_return_pct": str(bot.pnl_pct),
        "mode": bot.mode,
        "is_active": bot.is_active,
        "all_time_stats": all_time,
    }


@router.get("/bots/{bot_id}/pnl/daily")
async def get_daily_pnl(
    bot_id: UUID,
    date: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get daily P&L for a bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    target_date = None
    if date:
        try:
            target_date = datetime.fromisoformat(date)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format. Use ISO format (YYYY-MM-DD)",
            )

    tracker = ProfitTracker(bot_id, db)
    pnl = await tracker.calculate_daily_pnl(target_date)

    return {
        "bot_id": str(bot_id),
        **pnl,
    }


@router.get("/bots/{bot_id}/pnl/weekly")
async def get_weekly_pnl(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get weekly P&L for a bot."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    tracker = ProfitTracker(bot_id, db)
    pnl = await tracker.calculate_weekly_pnl()

    return {
        "bot_id": str(bot_id),
        **pnl,
    }


@router.get("/bots/{bot_id}/snapshots")
async def get_snapshots(
    bot_id: UUID,
    days: int = Query(default=30, le=365),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get daily snapshots for a bot."""
    start_date = datetime.utcnow().date() - timedelta(days=days)

    result = await db.execute(
        select(DailySnapshot)
        .where(
            DailySnapshot.bot_id == bot_id,
            DailySnapshot.snapshot_date >= start_date,
        )
        .order_by(DailySnapshot.snapshot_date.desc())
    )
    snapshots = result.scalars().all()

    return [
        {
            "date": s.snapshot_date.isoformat(),
            "starting_capital": str(s.starting_capital) if s.starting_capital else None,
            "ending_capital": str(s.ending_capital) if s.ending_capital else None,
            "total_pnl": str(s.total_pnl) if s.total_pnl else "0",
            "realized_pnl": str(s.realized_pnl) if s.realized_pnl else "0",
            "unrealized_pnl": str(s.unrealized_pnl) if s.unrealized_pnl else "0",
            "num_trades": s.num_trades,
            "win_rate": str(s.win_rate) if s.win_rate else None,
        }
        for s in snapshots
    ]


@router.get("/bots/{bot_id}/trades")
async def get_trade_history(
    bot_id: UUID,
    days: int = Query(default=30, le=365),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> list[dict]:
    """Get closed trade history for a bot."""
    start_date = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(Position)
        .where(
            Position.bot_id == bot_id,
            Position.status == "closed",
            Position.closed_at >= start_date,
        )
        .order_by(Position.closed_at.desc())
        .offset(skip)
        .limit(limit)
    )
    trades = result.scalars().all()

    return [
        {
            "id": str(t.id),
            "market_id": t.market_id,
            "outcome_id": t.outcome_id,
            "side": t.side,
            "quantity": str(t.quantity),
            "entry_price": str(t.avg_entry_price),
            "exit_price": str(t.current_price) if t.current_price else None,
            "pnl": str(t.unrealized_pnl) if t.unrealized_pnl else "0",
            "pnl_pct": str(t.pnl_pct),
            "close_reason": t.close_reason,
            "opened_at": t.created_at.isoformat(),
            "closed_at": t.closed_at.isoformat() if t.closed_at else None,
        }
        for t in trades
    ]


@router.get("/bots/{bot_id}/withdrawals")
async def get_withdrawals(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=20, le=100),
) -> list[dict]:
    """Get withdrawal history for a bot."""
    manager = WithdrawalManager(bot_id, db)
    return await manager.get_withdrawal_history(limit)


@router.post("/bots/{bot_id}/withdrawals")
async def request_withdrawal(
    bot_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Request a profit withdrawal."""
    result = await db.execute(
        select(BotConfig).where(BotConfig.id == bot_id)
    )
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot not found",
        )

    manager = WithdrawalManager(bot_id, db)

    # Calculate withdrawable amount
    calc = await manager.calculate_withdrawable_amount(
        bot.current_capital, bot.initial_capital
    )

    if calc.get("withdrawable", 0) <= 0:
        return {
            "status": "skipped",
            "reason": calc.get("reason", "No withdrawable amount"),
            **calc,
        }

    # For now, return calculation without executing
    # Actual execution would require wallet integration
    return {
        "status": "calculated",
        "withdrawable": str(calc["withdrawable"]),
        "current_capital": str(calc["current_capital"]),
        "capital_after_withdrawal": str(calc.get("capital_after_withdrawal")),
        "message": "Use /execute endpoint to process withdrawal",
    }
