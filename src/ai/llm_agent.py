"""LLM-powered market analysis agent."""

import json
import logging
from datetime import datetime
from typing import Any, Optional

from anthropic import AsyncAnthropic

from src.config import settings

logger = logging.getLogger(__name__)


class MarketAnalysisAgent:
    """
    LLM-powered agent for market analysis and trading insights.

    Uses Claude to analyze news, assess market sentiment,
    and provide trading recommendations.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the market analysis agent.

        Args:
            api_key: Anthropic API key (default: from settings)
        """
        self.api_key = api_key or settings.anthropic_api_key
        self._client: Optional[AsyncAnthropic] = None
        self.model = "claude-sonnet-4-20250514"
        self.max_tokens = 2000

    @property
    def client(self) -> AsyncAnthropic:
        """Get or create the Anthropic client."""
        if self._client is None:
            if not self.api_key:
                raise ValueError("Anthropic API key not configured")
            self._client = AsyncAnthropic(api_key=self.api_key)
        return self._client

    async def analyze_market(
        self,
        market: dict[str, Any],
        news: list[dict[str, Any]],
        price_history: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze a prediction market with LLM.

        Args:
            market: Market details (question, outcomes, current prices)
            news: Recent relevant news articles
            price_history: Historical price data

        Returns:
            Analysis with probability estimates and reasoning
        """
        prompt = self._build_analysis_prompt(market, news, price_history)

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self._get_system_prompt(),
                messages=[{"role": "user", "content": prompt}],
            )

            # Parse structured response
            result = self._parse_analysis_response(response.content[0].text)
            result["market_id"] = market.get("id")
            result["analyzed_at"] = datetime.utcnow().isoformat()

            return result

        except Exception as e:
            logger.error(f"Market analysis failed: {e}")
            return {
                "error": str(e),
                "market_id": market.get("id"),
            }

    async def analyze_news_impact(
        self,
        news_article: dict[str, Any],
        related_markets: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze how a news article might impact related markets.

        Args:
            news_article: News content and metadata
            related_markets: Markets that might be affected

        Returns:
            Impact assessment for each market
        """
        prompt = f"""Analyze how this news might impact the following prediction markets.

NEWS ARTICLE:
Title: {news_article.get('title', 'N/A')}
Source: {news_article.get('source', 'N/A')}
Published: {news_article.get('published_at', 'N/A')}
Content: {news_article.get('content', 'N/A')[:2000]}

RELATED MARKETS:
{json.dumps([{
    'id': m.get('id'),
    'question': m.get('question'),
    'current_yes_price': m.get('yes_price', 0.5)
} for m in related_markets], indent=2)}

For each market, provide:
1. Impact direction (bullish/bearish/neutral)
2. Impact magnitude (high/medium/low/none)
3. Affected outcome (yes/no)
4. Brief reasoning

Respond in JSON format:
{{
    "impacts": [
        {{
            "market_id": "...",
            "direction": "bullish|bearish|neutral",
            "magnitude": "high|medium|low|none",
            "affected_outcome": "yes|no",
            "reasoning": "..."
        }}
    ],
    "overall_confidence": 0.0-1.0
}}"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )

            return self._parse_json_response(response.content[0].text)

        except Exception as e:
            logger.error(f"News impact analysis failed: {e}")
            return {"error": str(e), "impacts": []}

    async def generate_trade_reasoning(
        self,
        signal: dict[str, Any],
        market: dict[str, Any],
        context: dict[str, Any],
    ) -> str:
        """
        Generate human-readable reasoning for a trade decision.

        Args:
            signal: Trading signal data
            market: Market information
            context: Additional context (price, indicators)

        Returns:
            Human-readable trade reasoning
        """
        prompt = f"""Generate a concise trading rationale for this signal.

MARKET: {market.get('question', 'N/A')}
SIGNAL TYPE: {signal.get('signal_type', 'N/A')}
DIRECTION: {signal.get('direction', 'N/A')}
PREDICTED PROBABILITY: {signal.get('predicted_prob', 'N/A')}
CURRENT PRICE: {context.get('current_price', 'N/A')}
CONFIDENCE: {signal.get('confidence', 'N/A')}

STRATEGY DATA:
{json.dumps(signal.get('reasoning', {}), indent=2)}

Write a 2-3 sentence explanation suitable for trade logging."""

        try:
            response = await self.client.messages.create(
                model="claude-haiku-4-20250514",  # Use smaller model
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}],
            )

            return response.content[0].text.strip()

        except Exception as e:
            logger.error(f"Trade reasoning generation failed: {e}")
            return f"Signal: {signal.get('signal_type')} {signal.get('direction')}"

    async def evaluate_market_quality(
        self, market: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Evaluate if a market is suitable for trading.

        Args:
            market: Market information

        Returns:
            Quality assessment with score and reasoning
        """
        prompt = f"""Evaluate this prediction market for trading suitability.

MARKET:
Question: {market.get('question', 'N/A')}
End Date: {market.get('end_date', 'N/A')}
Category: {market.get('category', 'N/A')}
Volume 24h: ${market.get('volume_24h', 0):,.0f}
Liquidity: ${market.get('liquidity', 0):,.0f}

Evaluate based on:
1. Question clarity (is the resolution criteria clear?)
2. Information availability (can we research this?)
3. Time horizon (is there enough time for the thesis to play out?)
4. Liquidity (can we enter/exit positions?)
5. Edge potential (is there likely to be mispricing?)

Respond in JSON:
{{
    "overall_score": 0.0-1.0,
    "tradeable": true|false,
    "clarity_score": 0.0-1.0,
    "information_score": 0.0-1.0,
    "time_horizon_score": 0.0-1.0,
    "liquidity_score": 0.0-1.0,
    "edge_potential_score": 0.0-1.0,
    "concerns": ["concern1", ...],
    "reasoning": "..."
}}"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}],
            )

            return self._parse_json_response(response.content[0].text)

        except Exception as e:
            logger.error(f"Market quality evaluation failed: {e}")
            return {"error": str(e), "tradeable": False}

    def _get_system_prompt(self) -> str:
        """Get the system prompt for market analysis."""
        return """You are an expert prediction market analyst. Your role is to:

1. Analyze prediction markets objectively using all available information
2. Estimate probabilities based on evidence, not speculation
3. Identify mispriced markets where current prices don't reflect true probabilities
4. Provide clear reasoning for your assessments

Guidelines:
- Be calibrated: if you say something is 70% likely, it should happen ~70% of the time
- Acknowledge uncertainty when information is limited
- Consider base rates and reference classes
- Watch for common biases (recency, availability, anchoring)
- Factor in market-specific dynamics (liquidity, time to resolution)

Always respond with structured analysis that can be parsed programmatically."""

    def _build_analysis_prompt(
        self,
        market: dict[str, Any],
        news: list[dict[str, Any]],
        price_history: list[dict[str, Any]],
    ) -> str:
        """Build the analysis prompt."""
        # Format price history
        price_summary = ""
        if price_history:
            recent = price_history[-24:]
            prices = [p.get("close", 0.5) for p in recent]
            if prices:
                price_summary = f"""
PRICE HISTORY (last 24 periods):
- Current: {prices[-1]:.3f}
- High: {max(prices):.3f}
- Low: {min(prices):.3f}
- Change: {((prices[-1] - prices[0]) / prices[0] * 100) if prices[0] else 0:.1f}%
"""

        # Format news
        news_summary = (
            "\n".join(
                [
                    f"- [{n.get('source', 'Unknown')}] {n.get('title', 'N/A')}"
                    for n in news[:5]
                ]
            )
            if news
            else "No recent news available."
        )

        return f"""Analyze this prediction market and provide probability estimates.

MARKET QUESTION: {market.get('question', 'N/A')}

OUTCOMES:
{json.dumps(market.get('outcomes', []), indent=2)}

CURRENT PRICES:
- Yes: {market.get('yes_price', 0.5):.3f}
- No: {market.get('no_price', 0.5):.3f}

{price_summary}

RECENT NEWS:
{news_summary}

MARKET METADATA:
- End Date: {market.get('end_date', 'N/A')}
- Volume 24h: ${market.get('volume_24h', 0):,.0f}
- Category: {market.get('category', 'N/A')}

Provide your analysis in this JSON format:
{{
    "estimated_yes_probability": 0.0-1.0,
    "confidence": 0.0-1.0,
    "edge_vs_market": -1.0 to 1.0,
    "recommendation": "buy_yes|buy_no|hold|avoid",
    "key_factors": ["factor1", "factor2", ...],
    "risks": ["risk1", "risk2", ...],
    "reasoning": "Your detailed analysis..."
}}"""

    def _parse_analysis_response(self, response_text: str) -> dict[str, Any]:
        """Parse LLM response into structured format."""
        return self._parse_json_response(response_text)

    def _parse_json_response(self, response_text: str) -> dict[str, Any]:
        """Parse JSON from LLM response."""
        try:
            # Extract JSON from response
            clean_text = (
                response_text.strip()
                .replace("```json", "")
                .replace("```", "")
                .strip()
            )
            return json.loads(clean_text)
        except json.JSONDecodeError:
            # Return raw text if not valid JSON
            return {
                "raw_response": response_text,
                "parse_error": True,
            }
