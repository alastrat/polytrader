"""Momentum trading strategy."""

import logging
from decimal import Decimal
from typing import Any, Optional

import numpy as np

from src.strategies.base import BaseStrategy, Signal, StrategyContext
from src.strategies.registry import register_strategy

logger = logging.getLogger(__name__)


@register_strategy("momentum")
class MomentumStrategy(BaseStrategy):
    """
    Price momentum strategy that identifies trending markets.

    Buys outcomes with positive price momentum and sells when momentum reverses.
    Uses moving average crossovers and rate of change indicators.
    """

    @property
    def name(self) -> str:
        return "Momentum"

    @property
    def description(self) -> str:
        return "Trend-following strategy using price momentum indicators"

    def get_required_data(self) -> list[str]:
        return ["price_feed", "historical_1h", "orderbook"]

    def get_default_parameters(self) -> dict[str, Any]:
        return {
            "fast_ma_period": 6,  # Fast moving average (hours)
            "slow_ma_period": 24,  # Slow moving average (hours)
            "roc_period": 12,  # Rate of change period
            "min_momentum": 0.02,  # Minimum momentum threshold
            "exit_momentum": -0.01,  # Exit when momentum drops below
            "min_volume": 1000,  # Minimum 24h volume
            "min_liquidity": 500,  # Minimum orderbook liquidity
            "stop_loss_pct": 0.15,  # Stop loss percentage
            "take_profit_pct": 0.30,  # Take profit percentage
        }

    async def generate_signals(self, context: StrategyContext) -> list[Signal]:
        """Generate momentum-based trading signals."""
        signals = []

        for market_id, market_data in context.market_data.items():
            for outcome in market_data.get("outcomes", []):
                signal = await self._analyze_outcome(market_id, outcome, context)
                if signal:
                    signals.append(signal)

        return signals

    async def _analyze_outcome(
        self,
        market_id: str,
        outcome: dict[str, Any],
        context: StrategyContext,
    ) -> Optional[Signal]:
        """Analyze a single outcome for momentum signals."""
        outcome_id = outcome["id"]
        current_price = Decimal(str(outcome.get("price", 0.5)))

        # Skip if price is at extremes
        if current_price <= Decimal("0.05") or current_price >= Decimal("0.95"):
            return None

        # Get historical prices
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        if len(historical) < self.parameters["slow_ma_period"]:
            return None  # Not enough data

        prices = np.array([float(h.get("close", 0.5)) for h in historical])

        # Calculate indicators
        fast_ma = np.mean(prices[-self.parameters["fast_ma_period"] :])
        slow_ma = np.mean(prices[-self.parameters["slow_ma_period"] :])

        if slow_ma == 0:
            return None

        # Momentum = (fast_ma - slow_ma) / slow_ma
        momentum = (fast_ma - slow_ma) / slow_ma

        # Rate of change
        roc_period = self.parameters["roc_period"]
        if len(prices) >= roc_period and prices[-roc_period] != 0:
            roc = (prices[-1] - prices[-roc_period]) / prices[-roc_period]
        else:
            roc = 0

        # Check if we already have a position
        position_key = self.get_position_key(market_id, outcome_id)
        has_position = position_key in self.positions

        # Generate entry signal
        if not has_position and momentum > self.parameters["min_momentum"]:
            # Validate volume
            if outcome.get("volume_24h", 0) < self.parameters["min_volume"]:
                return None

            # Calculate signal strength (0-1)
            strength = min(1.0, abs(momentum) / 0.10)  # Cap at 10% momentum

            # Confidence based on consistency
            confidence = self._calculate_confidence(prices, momentum)

            # Predicted probability
            predicted_prob = min(0.95, float(current_price) + momentum * 0.5)
            predicted_prob = max(0.05, predicted_prob)

            return Signal(
                strategy_id=self.strategy_id,
                market_id=market_id,
                outcome_id=outcome_id,
                signal_type="entry",
                direction="long",
                strength=Decimal(str(round(strength, 4))),
                predicted_prob=Decimal(str(round(predicted_prob, 4))),
                confidence=Decimal(str(round(confidence, 4))),
                stop_loss=current_price * (1 - Decimal(str(self.parameters["stop_loss_pct"]))),
                take_profit=current_price * (1 + Decimal(str(self.parameters["take_profit_pct"]))),
                reasoning={
                    "momentum": round(momentum, 4),
                    "roc": round(roc, 4),
                    "fast_ma": round(fast_ma, 4),
                    "slow_ma": round(slow_ma, 4),
                    "trigger": "momentum_crossover",
                },
                metadata={"strategy_type": "momentum"},
            )

        return None

    def _calculate_confidence(self, prices: np.ndarray, momentum: float) -> float:
        """Calculate confidence based on price consistency."""
        if len(prices) < 12:
            return 0.5

        # Higher confidence if momentum has been consistent
        returns = np.diff(prices) / prices[:-1]
        recent_returns = returns[-12:]
        positive_returns = np.sum(recent_returns > 0) / len(recent_returns)

        # Volatility penalty
        if len(returns) >= 24:
            volatility = np.std(returns[-24:])
            vol_penalty = min(1.0, volatility * 10)
        else:
            vol_penalty = 0.3

        confidence = positive_returns * (1 - vol_penalty * 0.3)
        return max(0.1, min(0.95, confidence))

    async def should_exit(
        self,
        position: dict[str, Any],
        context: StrategyContext,
    ) -> tuple[bool, str, Optional[Decimal]]:
        """Determine if position should be closed."""
        market_id = position["market_id"]
        outcome_id = position["outcome_id"]
        entry_price = Decimal(str(position["avg_entry_price"]))

        # Get current data
        market_data = context.market_data.get(market_id, {})
        outcome = next(
            (o for o in market_data.get("outcomes", []) if o["id"] == outcome_id),
            None,
        )

        if not outcome:
            return True, "outcome_not_found", None

        current_price = Decimal(str(outcome.get("price", 0.5)))

        # Calculate P&L
        pnl_pct = (current_price - entry_price) / entry_price if entry_price else Decimal("0")

        # Stop loss check
        if pnl_pct < -Decimal(str(self.parameters["stop_loss_pct"])):
            return True, "stop_loss", current_price

        # Take profit check
        if pnl_pct > Decimal(str(self.parameters["take_profit_pct"])):
            return True, "take_profit", current_price

        # Momentum reversal check
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        if len(historical) >= self.parameters["slow_ma_period"]:
            prices = np.array([float(h.get("close", 0.5)) for h in historical])
            fast_ma = np.mean(prices[-self.parameters["fast_ma_period"] :])
            slow_ma = np.mean(prices[-self.parameters["slow_ma_period"] :])

            if slow_ma > 0:
                momentum = (fast_ma - slow_ma) / slow_ma
                if momentum < self.parameters["exit_momentum"]:
                    return True, "momentum_reversal", current_price

        return False, "", None

    async def on_fill(self, order: dict[str, Any], position: dict[str, Any]) -> None:
        """Track position when order is filled."""
        position_key = self.get_position_key(
            position["market_id"], position["outcome_id"]
        )
        if order.get("side") == "BUY":
            self.positions[position_key] = position
        elif position_key in self.positions:
            del self.positions[position_key]
