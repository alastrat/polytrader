"""Risk management coordinator."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class RiskLimits:
    """Risk limit configuration."""

    max_position_size_pct: Decimal = Decimal("0.10")  # 10% per position
    max_total_exposure_pct: Decimal = Decimal("0.80")  # 80% total exposure
    max_single_market_pct: Decimal = Decimal("0.20")  # 20% per market
    max_correlation_exposure: Decimal = Decimal("0.30")  # 30% correlated
    max_drawdown_pct: Decimal = Decimal("0.20")  # 20% max drawdown
    daily_loss_limit_pct: Decimal = Decimal("0.10")  # 10% daily loss
    min_liquidity_ratio: Decimal = Decimal("10.0")  # 10x position size
    max_slippage_pct: Decimal = Decimal("0.02")  # 2% max slippage
    max_consecutive_losses: int = 5  # Pause after 5 losses

    @classmethod
    def from_settings(cls) -> "RiskLimits":
        """Create RiskLimits from application settings."""
        return cls(
            max_position_size_pct=settings.max_position_size_pct / 100,
            max_total_exposure_pct=settings.max_total_exposure_pct / 100,
            max_single_market_pct=settings.max_single_market_pct / 100,
            max_drawdown_pct=settings.max_drawdown_pct / 100,
            daily_loss_limit_pct=settings.daily_loss_limit_pct / 100,
        )


@dataclass
class RiskState:
    """Current risk state tracking."""

    peak_capital: Decimal = Decimal("0")
    current_drawdown: Decimal = Decimal("0")
    daily_pnl: Decimal = Decimal("0")
    daily_pnl_date: datetime = field(default_factory=datetime.utcnow)
    consecutive_losses: int = 0
    total_exposure: Decimal = Decimal("0")
    positions_by_market: dict[str, Decimal] = field(default_factory=dict)
    is_paused: bool = False
    pause_reason: Optional[str] = None
    last_updated: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert state to dictionary."""
        return {
            "peak_capital": str(self.peak_capital),
            "current_drawdown": str(self.current_drawdown),
            "daily_pnl": str(self.daily_pnl),
            "daily_pnl_date": self.daily_pnl_date.isoformat(),
            "consecutive_losses": self.consecutive_losses,
            "total_exposure": str(self.total_exposure),
            "positions_by_market": {
                k: str(v) for k, v in self.positions_by_market.items()
            },
            "is_paused": self.is_paused,
            "pause_reason": self.pause_reason,
            "last_updated": self.last_updated.isoformat(),
        }


class RiskManager:
    """
    Central risk management coordinator.

    Validates orders, calculates position sizes, monitors drawdown,
    and enforces risk limits.
    """

    def __init__(
        self,
        bot_id: str,
        limits: Optional[RiskLimits] = None,
        initial_capital: Optional[Decimal] = None,
    ):
        """
        Initialize risk manager.

        Args:
            bot_id: Bot identifier
            limits: Risk limit configuration
            initial_capital: Starting capital amount
        """
        self.bot_id = bot_id
        self.limits = limits or RiskLimits.from_settings()
        self.state = RiskState(
            peak_capital=initial_capital or Decimal("0")
        )

    async def validate_order(
        self,
        order: dict[str, Any],
        market_data: dict[str, Any],
        capital: Decimal,
    ) -> tuple[bool, str]:
        """
        Validate order against risk rules.

        Args:
            order: Order details (size, price, side, market_id)
            market_data: Current market data including orderbook
            capital: Current capital

        Returns:
            Tuple of (is_valid, reason)
        """
        if self.state.is_paused:
            return False, f"Trading paused: {self.state.pause_reason}"

        order_size = Decimal(str(order.get("size", 0)))
        order_price = Decimal(str(order.get("price", 0)))
        order_value = order_size * order_price

        if order_value <= 0:
            return False, "Invalid order value"

        # Check position size limit
        max_position = capital * self.limits.max_position_size_pct
        if order_value > max_position:
            return False, f"Order exceeds max position size (${max_position:.2f})"

        # Check total exposure
        new_total_exposure = self.state.total_exposure + order_value
        max_exposure = capital * self.limits.max_total_exposure_pct
        if new_total_exposure > max_exposure:
            return False, f"Would exceed total exposure limit (${max_exposure:.2f})"

        # Check single market exposure
        market_id = order.get("market_id", "")
        current_market_exposure = self.state.positions_by_market.get(
            market_id, Decimal("0")
        )
        new_market_exposure = current_market_exposure + order_value
        max_market = capital * self.limits.max_single_market_pct
        if new_market_exposure > max_market:
            return False, f"Would exceed single market limit (${max_market:.2f})"

        # Check liquidity
        orderbook = market_data.get("orderbook", {})
        if orderbook:
            available_liquidity = self._calculate_available_liquidity(
                orderbook, order.get("side", "BUY")
            )
            min_required = order_value * self.limits.min_liquidity_ratio
            if available_liquidity < min_required:
                return False, f"Insufficient liquidity (need ${min_required:.2f})"

            # Check expected slippage
            expected_slippage = self._estimate_slippage(
                orderbook, order.get("side", "BUY"), float(order_size)
            )
            if expected_slippage > float(self.limits.max_slippage_pct):
                return False, f"Expected slippage too high ({expected_slippage:.2%})"

        return True, "OK"

    async def check_drawdown(self, current_capital: Decimal) -> tuple[bool, Decimal]:
        """
        Check if drawdown limit exceeded.

        Args:
            current_capital: Current portfolio value

        Returns:
            Tuple of (exceeded, current_drawdown_pct)
        """
        # Update peak
        self.state.peak_capital = max(self.state.peak_capital, current_capital)

        if self.state.peak_capital == Decimal("0"):
            return False, Decimal("0")

        # Calculate drawdown
        drawdown = (self.state.peak_capital - current_capital) / self.state.peak_capital
        self.state.current_drawdown = drawdown

        exceeded = drawdown >= self.limits.max_drawdown_pct

        if exceeded and not self.state.is_paused:
            self._pause_trading(f"Max drawdown exceeded: {drawdown:.2%}")

        return exceeded, drawdown

    async def check_daily_loss(
        self, realized_pnl: Decimal, capital: Decimal
    ) -> tuple[bool, Decimal]:
        """Check if daily loss limit exceeded."""
        today = datetime.utcnow().date()
        state_date = self.state.daily_pnl_date.date()

        # Reset for new day
        if today != state_date:
            self.state.daily_pnl = Decimal("0")
            self.state.daily_pnl_date = datetime.utcnow()

        self.state.daily_pnl += realized_pnl

        if capital == 0:
            return False, Decimal("0")

        daily_loss_pct = abs(min(Decimal("0"), self.state.daily_pnl)) / capital
        exceeded = daily_loss_pct >= self.limits.daily_loss_limit_pct

        if exceeded and not self.state.is_paused:
            self._pause_trading(f"Daily loss limit exceeded: {daily_loss_pct:.2%}")

        return exceeded, daily_loss_pct

    async def record_trade_result(self, is_win: bool, pnl: Decimal) -> None:
        """Record trade result for tracking."""
        if is_win:
            self.state.consecutive_losses = 0
        else:
            self.state.consecutive_losses += 1

            if self.state.consecutive_losses >= self.limits.max_consecutive_losses:
                self._pause_trading(
                    f"Max consecutive losses: {self.state.consecutive_losses}"
                )

        self.state.last_updated = datetime.utcnow()

    async def update_exposure(self, market_id: str, delta: Decimal) -> None:
        """Update exposure tracking after trade."""
        self.state.total_exposure += delta
        self.state.total_exposure = max(Decimal("0"), self.state.total_exposure)

        current = self.state.positions_by_market.get(market_id, Decimal("0"))
        new_exposure = max(Decimal("0"), current + delta)

        if new_exposure > 0:
            self.state.positions_by_market[market_id] = new_exposure
        elif market_id in self.state.positions_by_market:
            del self.state.positions_by_market[market_id]

        self.state.last_updated = datetime.utcnow()

    def _pause_trading(self, reason: str) -> None:
        """Pause trading with reason."""
        self.state.is_paused = True
        self.state.pause_reason = reason
        self.state.last_updated = datetime.utcnow()
        logger.warning(f"Trading paused for bot {self.bot_id}: {reason}")

    def resume_trading(self) -> None:
        """Resume trading after manual review."""
        self.state.is_paused = False
        self.state.pause_reason = None
        self.state.last_updated = datetime.utcnow()
        logger.info(f"Trading resumed for bot {self.bot_id}")

    def reset_daily_stats(self) -> None:
        """Reset daily statistics."""
        self.state.daily_pnl = Decimal("0")
        self.state.daily_pnl_date = datetime.utcnow()
        self.state.last_updated = datetime.utcnow()

    def _calculate_available_liquidity(
        self, orderbook: dict[str, Any], side: str
    ) -> Decimal:
        """Calculate available liquidity on one side of book."""
        if side.upper() == "BUY":
            orders = orderbook.get("asks", [])
        else:
            orders = orderbook.get("bids", [])

        total = sum(
            float(o.get("size", 0)) * float(o.get("price", 0))
            for o in orders[:10]  # Top 10 levels
        )

        return Decimal(str(total))

    def _estimate_slippage(
        self, orderbook: dict[str, Any], side: str, size: float
    ) -> float:
        """Estimate execution slippage for order size."""
        if side.upper() == "BUY":
            orders = orderbook.get("asks", [])
        else:
            orders = orderbook.get("bids", [])

        if not orders:
            return 1.0  # Max slippage if no orderbook

        best_price = float(orders[0].get("price", 0))
        if best_price == 0:
            return 1.0

        remaining = size
        total_cost = 0.0

        for order in orders:
            order_size = float(order.get("size", 0))
            order_price = float(order.get("price", 0))

            fill_size = min(remaining, order_size)
            total_cost += fill_size * order_price
            remaining -= fill_size

            if remaining <= 0:
                break

        filled_size = size - remaining
        if filled_size <= 0:
            return 1.0

        avg_price = total_cost / filled_size
        slippage = abs(avg_price - best_price) / best_price

        return slippage

    def get_state(self) -> dict[str, Any]:
        """Get current risk state."""
        return self.state.to_dict()

    def get_limits(self) -> dict[str, Any]:
        """Get current risk limits."""
        return {
            "max_position_size_pct": str(self.limits.max_position_size_pct),
            "max_total_exposure_pct": str(self.limits.max_total_exposure_pct),
            "max_single_market_pct": str(self.limits.max_single_market_pct),
            "max_drawdown_pct": str(self.limits.max_drawdown_pct),
            "daily_loss_limit_pct": str(self.limits.daily_loss_limit_pct),
            "max_consecutive_losses": self.limits.max_consecutive_losses,
        }
