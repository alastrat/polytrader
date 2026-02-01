"""Position sizing calculations."""

import logging
from decimal import Decimal
from typing import Any

from src.risk.manager import RiskLimits, RiskState

logger = logging.getLogger(__name__)


class PositionSizer:
    """
    Calculate optimal position sizes using various methods.

    Supports Kelly criterion, fixed fractional, and volatility-based sizing.
    """

    def __init__(self, limits: RiskLimits):
        """
        Initialize position sizer.

        Args:
            limits: Risk limits configuration
        """
        self.limits = limits

    async def calculate(
        self,
        signal: dict[str, Any],
        capital: Decimal,
        current_positions: list[dict[str, Any]],
        risk_state: RiskState,
    ) -> Decimal:
        """
        Calculate position size using fractional Kelly criterion.

        Args:
            signal: Trading signal with predicted_prob and confidence
            capital: Current available capital
            current_positions: List of open positions
            risk_state: Current risk state

        Returns:
            Recommended position size in USD
        """
        if risk_state.is_paused:
            logger.debug("Position sizing skipped: trading paused")
            return Decimal("0")

        if capital <= 0:
            return Decimal("0")

        # Get signal parameters
        predicted_prob = float(signal.get("predicted_prob", 0.5))
        current_price = float(signal.get("current_price", 0.5))
        confidence = float(signal.get("confidence", 0.5))
        strength = float(signal.get("strength", 0.5))

        # Validate inputs
        if current_price <= 0 or current_price >= 1:
            return Decimal("0")

        if predicted_prob <= 0 or predicted_prob >= 1:
            return Decimal("0")

        # Calculate Kelly fraction
        kelly = self._calculate_kelly(predicted_prob, current_price)

        # Apply safety adjustments
        kelly = self._apply_adjustments(kelly, confidence, strength)

        # Calculate base position size
        base_size = capital * Decimal(str(kelly))

        # Apply position size cap
        max_position = capital * self.limits.max_position_size_pct
        position_size = min(base_size, max_position)

        # Check total exposure constraint
        total_exposure = sum(
            Decimal(str(p.get("value", 0))) for p in current_positions
        )
        max_total = capital * self.limits.max_total_exposure_pct
        remaining_capacity = max_total - total_exposure

        position_size = min(position_size, remaining_capacity)

        # Ensure non-negative
        return max(Decimal("0"), position_size)

    def _calculate_kelly(self, predicted_prob: float, current_price: float) -> float:
        """
        Calculate Kelly fraction.

        Kelly formula: f = (p * b - q) / b
        where:
            p = probability of win
            q = 1 - p (probability of loss)
            b = odds (net return if win)
        """
        p = predicted_prob
        q = 1 - p

        # Calculate odds
        # If we buy at current_price, we get 1/current_price if win (payout is 1)
        # So profit = (1 - current_price) / current_price
        if current_price <= 0:
            return 0.0

        b = (1 / current_price) - 1  # odds

        if b <= 0:
            return 0.0

        kelly = (p * b - q) / b

        return max(0.0, kelly)

    def _apply_adjustments(
        self, kelly: float, confidence: float, strength: float
    ) -> float:
        """
        Apply safety adjustments to Kelly fraction.

        1. Use fractional Kelly (25-50% of full Kelly)
        2. Scale by signal confidence
        3. Scale by signal strength
        """
        # Fractional Kelly: use 25% of full Kelly for safety
        fractional_kelly = kelly * 0.25

        # Scale by confidence (0-1)
        fractional_kelly *= confidence

        # Scale by signal strength (0-1)
        fractional_kelly *= strength

        # Cap at max position size percentage
        max_fraction = float(self.limits.max_position_size_pct)
        fractional_kelly = min(fractional_kelly, max_fraction)

        return fractional_kelly

    def calculate_fixed_fractional(
        self,
        capital: Decimal,
        fraction: Decimal = Decimal("0.02"),
    ) -> Decimal:
        """
        Calculate position size using fixed fractional method.

        Args:
            capital: Available capital
            fraction: Fraction of capital to risk (default 2%)

        Returns:
            Position size in USD
        """
        return capital * fraction

    def calculate_volatility_adjusted(
        self,
        capital: Decimal,
        volatility: float,
        target_risk: float = 0.02,
    ) -> Decimal:
        """
        Calculate position size adjusted for volatility.

        Args:
            capital: Available capital
            volatility: Asset volatility (standard deviation)
            target_risk: Target risk per trade (default 2%)

        Returns:
            Position size in USD
        """
        if volatility <= 0:
            return Decimal("0")

        # Size = (Capital * Target Risk) / Volatility
        size = float(capital) * target_risk / volatility

        return Decimal(str(max(0, size)))

    def adjust_for_correlation(
        self,
        position_size: Decimal,
        correlation_factor: float,
    ) -> Decimal:
        """
        Adjust position size for correlation with existing positions.

        Args:
            position_size: Base position size
            correlation_factor: Correlation with existing portfolio (0-1)

        Returns:
            Adjusted position size
        """
        # Reduce size for highly correlated positions
        adjustment = 1 - (correlation_factor * 0.5)
        return position_size * Decimal(str(adjustment))
