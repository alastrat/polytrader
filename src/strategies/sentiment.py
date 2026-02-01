"""Sentiment-based trading strategy using news and AI analysis."""

import logging
from decimal import Decimal
from typing import Any, Optional

from src.strategies.base import BaseStrategy, Signal, StrategyContext
from src.strategies.registry import register_strategy

logger = logging.getLogger(__name__)


@register_strategy("sentiment")
class SentimentStrategy(BaseStrategy):
    """
    Sentiment-based strategy using news and market sentiment.

    Analyzes news headlines and content to identify markets where
    sentiment may predict price movements before they occur.
    """

    @property
    def name(self) -> str:
        return "Sentiment"

    @property
    def description(self) -> str:
        return "News and sentiment analysis for predicting market movements"

    def get_required_data(self) -> list[str]:
        return ["price_feed", "news", "market_metadata"]

    def get_default_parameters(self) -> dict[str, Any]:
        return {
            "min_sentiment_score": 0.6,  # Minimum sentiment confidence
            "min_news_relevance": 0.7,  # Minimum relevance score
            "max_news_age_hours": 24,  # Maximum age of news to consider
            "min_price_divergence": 0.05,  # Min divergence from sentiment
            "position_hold_hours": 48,  # Expected holding period
            "stop_loss_pct": 0.15,
            "take_profit_pct": 0.25,
            "min_volume": 1000,
        }

    async def generate_signals(self, context: StrategyContext) -> list[Signal]:
        """Generate sentiment-based signals."""
        signals = []

        # Process news for each market
        for market_id, market_data in context.market_data.items():
            # Get relevant news for this market
            market_news = self._filter_market_news(
                market_id, market_data, context.news_data
            )

            if not market_news:
                continue

            # Analyze sentiment
            sentiment = self._analyze_news_sentiment(market_news)

            if not sentiment:
                continue

            # Check for trading opportunity
            signal = await self._evaluate_opportunity(
                market_id, market_data, sentiment, context
            )

            if signal:
                signals.append(signal)

        return signals

    def _filter_market_news(
        self,
        market_id: str,
        market_data: dict[str, Any],
        news_data: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Filter news relevant to a specific market."""
        market_question = market_data.get("question", "").lower()
        market_tags = [t.lower() for t in market_data.get("tags", [])]
        market_category = market_data.get("category", "").lower()

        relevant_news = []

        for article in news_data:
            title = article.get("title", "").lower()
            content = article.get("content", "").lower()

            # Check relevance based on keyword matching
            relevance_score = 0.0

            # Check tags
            for tag in market_tags:
                if tag in title or tag in content:
                    relevance_score += 0.3

            # Check category keywords
            if market_category and market_category in content:
                relevance_score += 0.2

            # Check question keywords (simple approach)
            question_words = market_question.split()[:5]  # First 5 words
            for word in question_words:
                if len(word) > 3 and word in content:
                    relevance_score += 0.1

            if relevance_score >= self.parameters["min_news_relevance"]:
                article["relevance_score"] = min(1.0, relevance_score)
                relevant_news.append(article)

        return relevant_news

    def _analyze_news_sentiment(
        self, news_items: list[dict[str, Any]]
    ) -> Optional[dict[str, Any]]:
        """
        Analyze sentiment from news items.

        Note: In production, this would call an LLM for proper analysis.
        This is a simplified version using keyword matching.
        """
        if not news_items:
            return None

        positive_keywords = [
            "win", "wins", "winning", "success", "positive", "gain", "gains",
            "increase", "increases", "rise", "rises", "up", "higher", "strong",
            "surge", "surges", "rally", "rallies", "boost", "growth", "growing",
            "confirm", "confirmed", "approve", "approved", "pass", "passes",
        ]

        negative_keywords = [
            "lose", "loses", "losing", "loss", "negative", "decline", "declines",
            "decrease", "decreases", "fall", "falls", "down", "lower", "weak",
            "drop", "drops", "crash", "crashes", "fail", "fails", "failure",
            "deny", "denied", "reject", "rejected", "block", "blocked",
        ]

        total_positive = 0
        total_negative = 0
        total_relevance = 0

        for article in news_items:
            text = f"{article.get('title', '')} {article.get('content', '')}".lower()
            relevance = article.get("relevance_score", 0.5)

            pos_count = sum(1 for kw in positive_keywords if kw in text)
            neg_count = sum(1 for kw in negative_keywords if kw in text)

            total_positive += pos_count * relevance
            total_negative += neg_count * relevance
            total_relevance += relevance

        if total_relevance == 0:
            return None

        # Calculate sentiment score (-1 to 1)
        total_mentions = total_positive + total_negative
        if total_mentions == 0:
            return None

        sentiment_score = (total_positive - total_negative) / total_mentions

        # Confidence based on volume of mentions and relevance
        confidence = min(1.0, total_mentions / 10) * (total_relevance / len(news_items))

        return {
            "score": sentiment_score,  # -1 (bearish) to 1 (bullish)
            "confidence": confidence,
            "positive_signals": int(total_positive),
            "negative_signals": int(total_negative),
            "num_articles": len(news_items),
        }

    async def _evaluate_opportunity(
        self,
        market_id: str,
        market_data: dict[str, Any],
        sentiment: dict[str, Any],
        context: StrategyContext,
    ) -> Optional[Signal]:
        """Evaluate if sentiment creates a trading opportunity."""
        outcomes = market_data.get("outcomes", [])
        if not outcomes:
            return None

        # Get "Yes" outcome (typically first)
        yes_outcome = outcomes[0]
        current_price = Decimal(str(yes_outcome.get("price", 0.5)))

        # Skip if at extremes
        if current_price <= Decimal("0.10") or current_price >= Decimal("0.90"):
            return None

        # Check volume
        if market_data.get("volume_24h", 0) < self.parameters["min_volume"]:
            return None

        sentiment_score = sentiment["score"]
        confidence = sentiment["confidence"]

        # Convert sentiment to implied probability
        # Sentiment of 1.0 -> 0.9 probability, -1.0 -> 0.1 probability
        implied_prob = 0.5 + (sentiment_score * 0.4)
        implied_prob = max(0.10, min(0.90, implied_prob))

        # Check divergence between sentiment and current price
        divergence = implied_prob - float(current_price)

        if abs(divergence) < self.parameters["min_price_divergence"]:
            return None

        # Only trade if confidence is high enough
        if confidence < self.parameters["min_sentiment_score"]:
            return None

        # Determine direction
        if divergence > 0:
            # Sentiment suggests YES outcome is underpriced
            direction = "long"
            predicted_prob = Decimal(str(round(implied_prob, 4)))
        else:
            # Sentiment suggests YES outcome is overpriced
            direction = "short"
            predicted_prob = Decimal(str(round(implied_prob, 4)))

        # Check position
        position_key = self.get_position_key(market_id, yes_outcome["id"])
        if position_key in self.positions:
            return None

        strength = min(1.0, abs(divergence) / 0.20)

        return Signal(
            strategy_id=self.strategy_id,
            market_id=market_id,
            outcome_id=yes_outcome["id"],
            signal_type="entry",
            direction=direction,
            strength=Decimal(str(round(strength, 4))),
            predicted_prob=predicted_prob,
            confidence=Decimal(str(round(confidence, 4))),
            stop_loss=current_price * (1 - Decimal(str(self.parameters["stop_loss_pct"]))),
            take_profit=current_price * (1 + Decimal(str(self.parameters["take_profit_pct"]))),
            reasoning={
                "sentiment_score": round(sentiment_score, 4),
                "implied_prob": round(implied_prob, 4),
                "divergence": round(divergence, 4),
                "positive_signals": sentiment["positive_signals"],
                "negative_signals": sentiment["negative_signals"],
                "num_articles": sentiment["num_articles"],
                "trigger": "sentiment_divergence",
            },
            metadata={"strategy_type": "sentiment"},
        )

    async def should_exit(
        self,
        position: dict[str, Any],
        context: StrategyContext,
    ) -> tuple[bool, str, Optional[Decimal]]:
        """Determine if position should be closed."""
        market_id = position["market_id"]
        outcome_id = position["outcome_id"]
        entry_price = Decimal(str(position["avg_entry_price"]))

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

        # Take profit
        if pnl_pct > Decimal(str(self.parameters["take_profit_pct"])):
            return True, "take_profit", current_price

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
