"""ML-based probability prediction."""

import logging
from decimal import Decimal
from typing import Any, Optional

import numpy as np

logger = logging.getLogger(__name__)


class ProbabilityPredictor:
    """
    ML-based probability predictor for markets.

    Uses historical data and features to predict outcome probabilities.
    """

    def __init__(self):
        """Initialize the predictor."""
        self.model = None
        self._is_trained = False

    async def predict(
        self,
        market_data: dict[str, Any],
        historical_data: list[dict[str, Any]],
        features: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """
        Predict probability for a market outcome.

        Args:
            market_data: Current market information
            historical_data: Historical price data
            features: Additional features for prediction

        Returns:
            Prediction with probability and confidence
        """
        # Extract features
        feature_vector = self._extract_features(
            market_data, historical_data, features or {}
        )

        if feature_vector is None:
            return {
                "predicted_prob": Decimal("0.5"),
                "confidence": Decimal("0.1"),
                "method": "fallback",
            }

        # Simple prediction based on momentum and mean reversion
        prediction = self._simple_prediction(feature_vector)

        return {
            "predicted_prob": Decimal(str(round(prediction["probability"], 4))),
            "confidence": Decimal(str(round(prediction["confidence"], 4))),
            "features": feature_vector,
            "method": "simple_ensemble",
        }

    def _extract_features(
        self,
        market_data: dict[str, Any],
        historical_data: list[dict[str, Any]],
        additional_features: dict[str, Any],
    ) -> Optional[dict[str, float]]:
        """Extract features for prediction."""
        if not historical_data or len(historical_data) < 10:
            return None

        prices = np.array([h.get("close", 0.5) for h in historical_data])
        current_price = float(market_data.get("current_price", prices[-1]))

        # Price-based features
        returns = np.diff(prices) / prices[:-1]

        features = {
            "current_price": current_price,
            "price_mean_24h": float(np.mean(prices[-24:])) if len(prices) >= 24 else float(np.mean(prices)),
            "price_std_24h": float(np.std(prices[-24:])) if len(prices) >= 24 else float(np.std(prices)),
            "momentum_6h": float(np.mean(returns[-6:])) if len(returns) >= 6 else 0,
            "momentum_24h": float(np.mean(returns[-24:])) if len(returns) >= 24 else float(np.mean(returns)),
            "volatility": float(np.std(returns)) if len(returns) > 0 else 0,
            "rsi": self._calculate_rsi(prices),
            "price_vs_mean": (current_price - float(np.mean(prices))) / max(float(np.std(prices)), 0.001),
        }

        # Add volume if available
        if "volume_24h" in market_data:
            features["volume_24h"] = float(market_data["volume_24h"])

        # Add additional features
        features.update(additional_features)

        return features

    def _simple_prediction(self, features: dict[str, float]) -> dict[str, float]:
        """
        Simple ensemble prediction using multiple signals.

        Combines momentum, mean reversion, and current price signals.
        """
        current_price = features.get("current_price", 0.5)

        # Momentum signal
        momentum_6h = features.get("momentum_6h", 0)
        momentum_24h = features.get("momentum_24h", 0)
        momentum_signal = current_price + (momentum_6h * 0.3 + momentum_24h * 0.2)

        # Mean reversion signal
        price_vs_mean = features.get("price_vs_mean", 0)
        mean_price = features.get("price_mean_24h", 0.5)
        # If price is far from mean, expect reversion
        reversion_signal = mean_price - (price_vs_mean * 0.1 * mean_price)

        # RSI signal
        rsi = features.get("rsi", 50)
        if rsi < 30:  # Oversold
            rsi_signal = current_price + 0.05
        elif rsi > 70:  # Overbought
            rsi_signal = current_price - 0.05
        else:
            rsi_signal = current_price

        # Ensemble: weighted average
        predicted_prob = (
            momentum_signal * 0.3
            + reversion_signal * 0.3
            + rsi_signal * 0.2
            + current_price * 0.2
        )

        # Clamp to valid range
        predicted_prob = max(0.05, min(0.95, predicted_prob))

        # Calculate confidence based on signal agreement
        signals = [momentum_signal, reversion_signal, rsi_signal, current_price]
        signal_std = np.std(signals)
        confidence = max(0.1, min(0.9, 1 - signal_std * 2))

        return {
            "probability": predicted_prob,
            "confidence": confidence,
        }

    def _calculate_rsi(self, prices: np.ndarray, period: int = 14) -> float:
        """Calculate Relative Strength Index."""
        if len(prices) < period + 1:
            return 50.0

        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])

        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return float(rsi)

    async def train(
        self,
        training_data: list[dict[str, Any]],
        labels: list[float],
    ) -> dict[str, Any]:
        """
        Train the prediction model.

        Args:
            training_data: List of feature dictionaries
            labels: Actual outcomes (0 or 1)

        Returns:
            Training results
        """
        # Placeholder for actual ML training
        # In production, this would train an XGBoost or similar model
        logger.info(f"Training with {len(training_data)} samples")
        self._is_trained = True

        return {
            "samples": len(training_data),
            "status": "trained",
        }

    def is_trained(self) -> bool:
        """Check if model is trained."""
        return self._is_trained
