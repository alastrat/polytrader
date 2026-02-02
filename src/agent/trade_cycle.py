"""
Autonomous Trade Cycle Runner.

Orchestrates the full trading cycle for an agent:
1. Portfolio review and risk check
2. Market analysis with personality-specific strategies
3. Trade opportunity identification
4. Position sizing and execution
5. Memory updates with learnings

Can be triggered via API or scheduled (cron).
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from src.agent.gateway import gateway
from src.agent.prompts import (
    TRADING_CYCLE_PROMPT,
    POSITION_REVIEW_PROMPT,
    RISK_CHECK_PROMPT,
    get_personality_prompt,
    format_prompt,
)
from src.config import settings

logger = logging.getLogger(__name__)


class TradeCycleRunner:
    """
    Orchestrates autonomous trading cycles for an agent.

    The cycle follows a structured approach:
    1. Risk check - ensure within limits before trading
    2. Position review - check existing positions
    3. Market scan - identify opportunities
    4. Analysis - deep dive on top candidates
    5. Execution - place trades with appropriate sizing
    6. Memory update - record learnings
    """

    def __init__(
        self,
        agent_id: UUID,
        bot_id: UUID,
        personality: str = "superforecaster",
        max_trades_per_cycle: int = 2,
    ):
        self.agent_id = agent_id
        self.bot_id = bot_id
        self.personality = personality
        self.max_trades_per_cycle = max_trades_per_cycle

    async def run_full_cycle(self) -> dict:
        """
        Execute a complete trading cycle.

        Returns:
            Dictionary with cycle results including:
            - trades_executed: Number of trades placed
            - markets_analyzed: Number of markets reviewed
            - response: Agent's full response
            - duration_seconds: Time taken
        """
        start_time = datetime.utcnow()

        logger.info(f"Starting trade cycle for agent {self.agent_id}")

        # Build the cycle prompt with personality-specific guidance
        cycle_prompt = self._build_cycle_prompt()

        try:
            # Execute through gateway for proper queuing
            response = await gateway.handle_request(
                agent_id=self.agent_id,
                message=cycle_prompt,
                channel="cron",  # Mark as automated
                bot_id=self.bot_id,
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            # Parse results from response (best effort)
            results = self._parse_cycle_results(response)
            results["duration_seconds"] = duration
            results["response"] = response

            logger.info(
                f"Trade cycle completed for agent {self.agent_id}: "
                f"{results.get('trades_executed', 0)} trades in {duration:.1f}s"
            )

            return results

        except Exception as e:
            logger.error(f"Trade cycle failed for agent {self.agent_id}: {e}")
            return {
                "error": str(e),
                "trades_executed": 0,
                "duration_seconds": (datetime.utcnow() - start_time).total_seconds(),
            }

    async def run_position_review(self) -> dict:
        """
        Run a position review cycle (no new trades).

        Useful for periodic check-ins on existing positions.
        """
        review_prompt = self._build_review_prompt()

        try:
            response = await gateway.handle_request(
                agent_id=self.agent_id,
                message=review_prompt,
                channel="cron",
                bot_id=self.bot_id,
            )

            return {
                "review_complete": True,
                "response": response,
            }

        except Exception as e:
            logger.error(f"Position review failed: {e}")
            return {"error": str(e)}

    async def run_risk_check(self) -> dict:
        """
        Run a risk assessment only.

        Returns risk status without executing trades.
        """
        risk_prompt = RISK_CHECK_PROMPT

        try:
            response = await gateway.handle_request(
                agent_id=self.agent_id,
                message=risk_prompt,
                channel="api",
                bot_id=self.bot_id,
            )

            return {
                "risk_check_complete": True,
                "response": response,
            }

        except Exception as e:
            logger.error(f"Risk check failed: {e}")
            return {"error": str(e)}

    def _build_cycle_prompt(self) -> str:
        """Build the full trading cycle prompt with personality context."""

        # Get personality-specific guidance
        personality_guidance = self._get_personality_trading_guidance()

        # Build the complete prompt
        prompt = f"""# Autonomous Trading Cycle

{TRADING_CYCLE_PROMPT}

## Your Trading Personality: {self.personality.upper()}

{personality_guidance}

## Constraints for This Cycle
- Maximum new trades: {self.max_trades_per_cycle}
- Always check risk limits before trading
- Document your probability estimates explicitly
- Size positions based on your edge and conviction

## Important
- If you don't find opportunities with sufficient edge, it's fine to pass
- Quality over quantity - only trade when you have genuine conviction
- Update your memory with any market insights, even if you don't trade

Begin your trading cycle now."""

        return prompt

    def _build_review_prompt(self) -> str:
        """Build position review prompt."""

        return f"""# Position Review Cycle

{POSITION_REVIEW_PROMPT}

## Your Trading Personality: {self.personality.upper()}

Apply your {self.personality} approach to evaluating current positions:
- Are they still aligned with your trading philosophy?
- Have the probabilities shifted in your favor or against?
- Should you adjust sizes based on new information?

Begin your position review now."""

    def _get_personality_trading_guidance(self) -> str:
        """Get trading guidance specific to the personality type."""

        guidance = {
            "superforecaster": """
As a Superforecaster, apply these principles to this cycle:

**Opportunity Identification:**
- Look for markets where you can apply reference class forecasting
- Identify questions where your calibrated probability differs from market price
- Prefer markets where information is available but not fully priced in

**Position Sizing:**
- Use Kelly criterion with fractional sizing (0.25-0.5 Kelly)
- Scale position with your confidence in the probability estimate
- Never bet more than 5% on a single outcome

**Edge Calculation:**
- Your edge = (Your probability × Payout) - 1
- Only trade when edge > 5%
- Document your confidence interval (e.g., "65% ± 10%")

**Decision Criteria:**
- Require at least 2-3 independent factors supporting your view
- Consider what information would change your mind
- Be explicit about key uncertainties""",

            "aggressive": """
As an Aggressive trader, apply these principles:

**Opportunity Identification:**
- Look for markets with high conviction opportunities
- Favor markets with larger price movements expected
- Accept higher volatility for higher returns

**Position Sizing:**
- Comfortable with larger positions when conviction is high
- Can use up to 1x Kelly when very confident
- Willing to concentrate in best ideas

**Edge Calculation:**
- Target higher edges (>10%) to justify concentrated positions
- Momentum signals can increase position size
- Consider timing - move faster on time-sensitive opportunities

**Decision Criteria:**
- High conviction required - 75%+ confidence for large positions
- Look for asymmetric payoffs
- Accept more frequent losses for larger wins""",

            "conservative": """
As a Conservative trader, apply these principles:

**Opportunity Identification:**
- Prefer markets with high certainty outcomes
- Look for low-volatility opportunities with steady returns
- Favor well-researched, data-rich markets

**Position Sizing:**
- Use smaller position sizes (0.1-0.25 Kelly max)
- Never risk more than 2% on a single trade
- Diversify across multiple uncorrelated positions

**Edge Calculation:**
- Require higher edges (>15%) before trading
- Apply significant margin of safety to estimates
- Be conservative in probability assessments

**Decision Criteria:**
- Multiple confirming data sources required
- Prefer positions with defined downside
- Wait for high-probability setups""",

            "contrarian": """
As a Contrarian trader, apply these principles:

**Opportunity Identification:**
- Look for markets where crowd sentiment may be wrong
- Identify extreme prices driven by recency bias
- Find opportunities where narrative has overshot fundamentals

**Position Sizing:**
- Scale position with degree of mispricing
- Average into positions as contrarian view develops
- Be patient - contrarian bets may take time to pay off

**Edge Calculation:**
- Focus on reversals from extreme prices
- Historical base rates vs current panic/euphoria
- Consider time horizon - some contrarian bets need patience

**Decision Criteria:**
- Ask "Why is everyone wrong here?"
- Identify the catalyst for correction
- Be prepared for temporary unrealized losses""",
        }

        return guidance.get(self.personality, guidance["superforecaster"])

    def _parse_cycle_results(self, response: str) -> dict:
        """
        Parse cycle results from agent response.

        Attempts to extract structured information from the response.
        This is best-effort parsing since responses are free-form.
        """
        results = {
            "trades_executed": 0,
            "markets_analyzed": 0,
            "passed": False,
        }

        response_lower = response.lower()

        # Check if trades were placed
        trade_indicators = [
            "placed order", "executed trade", "place_order",
            "bought", "sold", "placed a trade",
        ]
        for indicator in trade_indicators:
            if indicator in response_lower:
                # Try to count trades (rough estimate)
                count = response_lower.count("place_order")
                results["trades_executed"] = max(count, 1)
                break

        # Check if agent passed on trading
        pass_indicators = [
            "no trades", "passing", "not trading",
            "insufficient edge", "no opportunities",
        ]
        for indicator in pass_indicators:
            if indicator in response_lower:
                results["passed"] = True
                break

        # Estimate markets analyzed
        if "get_markets" in response_lower or "analyzed" in response_lower:
            # Best effort count
            results["markets_analyzed"] = response_lower.count("market") // 3
            results["markets_analyzed"] = max(results["markets_analyzed"], 1)

        return results


# Convenience functions for direct use

async def run_trade_cycle(
    agent_id: UUID,
    bot_id: UUID,
    personality: str = "superforecaster",
) -> dict:
    """Run a single trade cycle for an agent."""
    runner = TradeCycleRunner(
        agent_id=agent_id,
        bot_id=bot_id,
        personality=personality,
    )
    return await runner.run_full_cycle()


async def run_position_review(agent_id: UUID, bot_id: UUID) -> dict:
    """Run a position review for an agent."""
    runner = TradeCycleRunner(agent_id=agent_id, bot_id=bot_id)
    return await runner.run_position_review()


async def run_risk_check(agent_id: UUID, bot_id: UUID) -> dict:
    """Run a risk check for an agent."""
    runner = TradeCycleRunner(agent_id=agent_id, bot_id=bot_id)
    return await runner.run_risk_check()
