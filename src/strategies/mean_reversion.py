"""Mean reversion trading strategy."""

import logging
from decimal import Decimal
from typing import Any, Optional

import numpy as np

from src.strategies.base import BaseStrategy, Signal, StrategyContext
from src.strategies.registry import register_strategy

logger = logging.getLogger(__name__)


@register_strategy("mean_reversion")
class MeanReversionStrategy(BaseStrategy):
    """
    Mean reversion strategy that identifies overextended price moves.

    Buys when price is significantly below the moving average (oversold)
    and sells when price is significantly above (overbought).
    Uses Bollinger Bands and RSI-like indicators.
    """

    @property
    def name(self) -> str:
        return "Mean Reversion"

    @property
    def description(self) -> str:
        return "Counter-trend strategy buying oversold and selling overbought conditions"

    def get_required_data(self) -> list[str]:
        return ["price_feed", "historical_1h", "orderbook"]

    def get_default_parameters(self) -> dict[str, Any]:
        return {
            "lookback_period": 24,  # Hours for calculating mean
            "std_threshold": 2.0,  # Standard deviations for entry
            "exit_threshold": 0.5,  # Std devs for exit (closer to mean)
            "rsi_period": 14,  # RSI calculation period
            "rsi_oversold": 30,  # RSI oversold threshold
            "rsi_overbought": 70,  # RSI overbought threshold
            "min_volume": 500,  # Minimum 24h volume
            "max_position_time_hours": 48,  # Max hours to hold position
            "stop_loss_pct": 0.20,  # Stop loss percentage
        }

    async def generate_signals(self, context: StrategyContext) -> list[Signal]:
        """Generate mean reversion signals."""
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
        """Analyze a single outcome for mean reversion signals."""
        outcome_id = outcome["id"]
        current_price = Decimal(str(outcome.get("price", 0.5)))

        # Skip extreme prices
        if current_price <= Decimal("0.10") or current_price >= Decimal("0.90"):
            return None

        # Get historical prices
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        lookback = self.parameters["lookback_period"]
        if len(historical) < lookback:
            return None

        prices = np.array([float(h.get("close", 0.5)) for h in historical[-lookback:]])

        # Calculate Bollinger Bands
        mean = np.mean(prices)
        std = np.std(prices)

        if std == 0:
            return None

        # Calculate z-score (how many std devs from mean)
        z_score = (float(current_price) - mean) / std

        # Calculate RSI
        rsi = self._calculate_rsi(prices, self.parameters["rsi_period"])

        # Check if we have a position
        position_key = self.get_position_key(market_id, outcome_id)
        has_position = position_key in self.positions

        # Entry signals
        if not has_position:
            # Oversold: price below lower band AND RSI low
            if (
                z_score < -self.parameters["std_threshold"]
                and rsi < self.parameters["rsi_oversold"]
            ):
                # Buy signal - expect price to revert up
                strength = min(1.0, abs(z_score) / 3.0)
                confidence = self._calculate_confidence(z_score, rsi, "oversold")

                # Predict reversion toward mean
                predicted_prob = min(0.90, mean + std * 0.5)
                predicted_prob = max(0.10, predicted_prob)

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
                    take_profit=Decimal(str(round(mean, 4))),
                    reasoning={
                        "z_score": round(z_score, 4),
                        "rsi": round(rsi, 2),
                        "mean": round(mean, 4),
                        "std": round(std, 4),
                        "trigger": "oversold",
                    },
                    metadata={"strategy_type": "mean_reversion"},
                )

            # Overbought: price above upper band AND RSI high
            # Note: In prediction markets, we typically go long on the opposite outcome
            # rather than shorting, but we can signal this as a "sell" or "short" direction
            if (
                z_score > self.parameters["std_threshold"]
                and rsi > self.parameters["rsi_overbought"]
            ):
                strength = min(1.0, abs(z_score) / 3.0)
                confidence = self._calculate_confidence(z_score, rsi, "overbought")

                predicted_prob = max(0.10, mean - std * 0.5)
                predicted_prob = min(0.90, predicted_prob)

                return Signal(
                    strategy_id=self.strategy_id,
                    market_id=market_id,
                    outcome_id=outcome_id,
                    signal_type="entry",
                    direction="short",  # Signal to potentially buy the opposite outcome
                    strength=Decimal(str(round(strength, 4))),
                    predicted_prob=Decimal(str(round(predicted_prob, 4))),
                    confidence=Decimal(str(round(confidence, 4))),
                    take_profit=Decimal(str(round(mean, 4))),
                    reasoning={
                        "z_score": round(z_score, 4),
                        "rsi": round(rsi, 2),
                        "mean": round(mean, 4),
                        "std": round(std, 4),
                        "trigger": "overbought",
                    },
                    metadata={"strategy_type": "mean_reversion"},
                )

        return None

    def _calculate_rsi(self, prices: np.ndarray, period: int) -> float:
        """Calculate Relative Strength Index."""
        if len(prices) < period + 1:
            return 50.0  # Neutral

        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])

        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def _calculate_confidence(
        self, z_score: float, rsi: float, condition: str
    ) -> float:
        """Calculate confidence based on indicator agreement."""
        # Higher confidence when both z-score and RSI agree strongly
        z_confidence = min(1.0, abs(z_score) / 3.0)

        if condition == "oversold":
            rsi_confidence = (self.parameters["rsi_oversold"] - rsi) / self.parameters["rsi_oversold"]
        else:
            rsi_confidence = (rsi - self.parameters["rsi_overbought"]) / (100 - self.parameters["rsi_overbought"])

        rsi_confidence = max(0, min(1.0, rsi_confidence))

        # Combined confidence
        confidence = (z_confidence * 0.6 + rsi_confidence * 0.4)
        return max(0.1, min(0.90, confidence))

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
        pnl_pct = (current_price - entry_price) / entry_price if entry_price else Decimal("0")

        # Stop loss
        if pnl_pct < -Decimal(str(self.parameters["stop_loss_pct"])):
            return True, "stop_loss", current_price

        # Check if price has reverted to mean
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        if len(historical) >= self.parameters["lookback_period"]:
            prices = np.array([
                float(h.get("close", 0.5))
                for h in historical[-self.parameters["lookback_period"]:]
            ])
            mean = np.mean(prices)
            std = np.std(prices)

            if std > 0:
                z_score = (float(current_price) - mean) / std

                # Exit when price returns close to mean
                if abs(z_score) < self.parameters["exit_threshold"]:
                    return True, "mean_reversion_complete", current_price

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
