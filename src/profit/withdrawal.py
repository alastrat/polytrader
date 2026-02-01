"""Profit withdrawal management."""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.db.models import Withdrawal, DailySnapshot
from src.profit.tracker import ProfitTracker

logger = logging.getLogger(__name__)


class WithdrawalManager:
    """
    Manage profit withdrawals.

    Calculates withdrawable amounts, enforces reserve requirements,
    and tracks withdrawal history.
    """

    def __init__(
        self,
        bot_id: UUID,
        db_session: AsyncSession,
        wallet_manager: Optional[Any] = None,
    ):
        """
        Initialize withdrawal manager.

        Args:
            bot_id: Bot identifier
            db_session: Database session
            wallet_manager: Wallet manager for executing withdrawals
        """
        self.bot_id = bot_id
        self.db = db_session
        self.wallet = wallet_manager
        self.profit_tracker = ProfitTracker(bot_id, db_session)

    async def calculate_withdrawable_amount(
        self,
        current_capital: Decimal,
        initial_capital: Decimal,
        withdrawal_pct: Optional[Decimal] = None,
    ) -> dict[str, Any]:
        """
        Calculate safe withdrawal amount.

        Rules:
        1. Only withdraw from net profit (not principal)
        2. Maintain minimum reserve
        3. Apply configured withdrawal percentage

        Args:
            current_capital: Current portfolio value
            initial_capital: Initial capital invested
            withdrawal_pct: Override withdrawal percentage

        Returns:
            Dictionary with withdrawal calculation details
        """
        withdrawal_pct = withdrawal_pct or (settings.profit_withdrawal_pct / 100)

        # Calculate profit
        total_profit = current_capital - initial_capital

        if total_profit <= 0:
            return {
                "withdrawable": Decimal("0"),
                "reason": "No profit available",
                "current_capital": current_capital,
                "total_profit": total_profit,
            }

        # Calculate base withdrawal (percentage of profit)
        base_withdrawal = total_profit * withdrawal_pct

        # Calculate minimum reserve (configurable, default 50% of initial)
        reserve_pct = settings.reserve_pct / 100
        min_reserve = initial_capital * reserve_pct

        # Maximum withdrawable without going below reserve
        max_withdrawable = max(Decimal("0"), current_capital - min_reserve)

        # Final withdrawal amount
        withdrawal_amount = min(base_withdrawal, max_withdrawable)

        # Apply minimum withdrawal threshold
        min_withdrawal = settings.min_withdrawal_usd
        if withdrawal_amount < min_withdrawal:
            return {
                "withdrawable": Decimal("0"),
                "reason": f"Amount below minimum (${min_withdrawal})",
                "calculated_amount": withdrawal_amount,
                "current_capital": current_capital,
                "total_profit": total_profit,
            }

        return {
            "withdrawable": withdrawal_amount,
            "current_capital": current_capital,
            "initial_capital": initial_capital,
            "total_profit": total_profit,
            "withdrawal_pct": withdrawal_pct,
            "min_reserve": min_reserve,
            "capital_after_withdrawal": current_capital - withdrawal_amount,
        }

    async def execute_withdrawal(
        self,
        amount: Decimal,
        to_address: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Execute a profit withdrawal.

        Args:
            amount: Amount to withdraw
            to_address: Destination address (default: settings)

        Returns:
            Withdrawal result with transaction details
        """
        to_address = to_address or settings.effective_withdrawal_address

        if not to_address:
            return {
                "status": "failed",
                "error": "No withdrawal address configured",
            }

        if not self.wallet:
            return {
                "status": "failed",
                "error": "Wallet manager not configured",
            }

        # Create withdrawal record
        withdrawal = Withdrawal(
            bot_id=self.bot_id,
            amount=amount,
            status="pending",
            withdrawal_type="profit",
            period_start=datetime.utcnow().date() - timedelta(days=7),
            period_end=datetime.utcnow().date(),
        )
        self.db.add(withdrawal)
        await self.db.flush()

        try:
            # Execute on-chain withdrawal
            tx_hash = await self.wallet.withdraw_usdc(amount, to_address)

            # Update record
            withdrawal.tx_hash = tx_hash
            withdrawal.status = "success"
            await self.db.flush()

            logger.info(
                f"Withdrawal executed: ${amount} to {to_address[:10]}..., "
                f"tx: {tx_hash}"
            )

            return {
                "status": "success",
                "withdrawal_id": str(withdrawal.id),
                "amount": amount,
                "tx_hash": tx_hash,
                "to_address": to_address,
            }

        except Exception as e:
            withdrawal.status = "failed"
            await self.db.flush()

            logger.error(f"Withdrawal failed: {e}")
            return {
                "status": "failed",
                "withdrawal_id": str(withdrawal.id),
                "error": str(e),
            }

    async def get_withdrawal_history(
        self, limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        Get recent withdrawal history.

        Args:
            limit: Maximum number of records

        Returns:
            List of withdrawal records
        """
        result = await self.db.execute(
            select(Withdrawal)
            .where(Withdrawal.bot_id == self.bot_id)
            .order_by(Withdrawal.created_at.desc())
            .limit(limit)
        )
        withdrawals = result.scalars().all()

        return [
            {
                "id": str(w.id),
                "amount": str(w.amount),
                "status": w.status,
                "tx_hash": w.tx_hash,
                "withdrawal_type": w.withdrawal_type,
                "period_start": w.period_start.isoformat() if w.period_start else None,
                "period_end": w.period_end.isoformat() if w.period_end else None,
                "created_at": w.created_at.isoformat(),
            }
            for w in withdrawals
        ]

    async def get_total_withdrawn(self) -> Decimal:
        """Get total amount withdrawn for this bot."""
        result = await self.db.execute(
            select(Withdrawal)
            .where(
                Withdrawal.bot_id == self.bot_id,
                Withdrawal.status == "success",
            )
        )
        withdrawals = result.scalars().all()

        return sum(w.amount for w in withdrawals)

    async def schedule_weekly_withdrawal(
        self,
        current_capital: Decimal,
        initial_capital: Decimal,
    ) -> dict[str, Any]:
        """
        Schedule and execute weekly profit withdrawal.

        Args:
            current_capital: Current portfolio value
            initial_capital: Initial capital invested

        Returns:
            Withdrawal result or skip reason
        """
        # Calculate withdrawable amount
        calc = await self.calculate_withdrawable_amount(
            current_capital, initial_capital
        )

        if calc.get("withdrawable", Decimal("0")) <= 0:
            return {
                "status": "skipped",
                "reason": calc.get("reason", "No withdrawable amount"),
                **calc,
            }

        # Execute withdrawal
        result = await self.execute_withdrawal(calc["withdrawable"])

        # Add calculation details to result
        result.update({
            "current_capital": current_capital,
            "initial_capital": initial_capital,
            "capital_after": calc.get("capital_after_withdrawal"),
        })

        return result
