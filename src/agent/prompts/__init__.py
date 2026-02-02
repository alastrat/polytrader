"""
Agent Prompts Module.

Contains system prompts and dynamic prompt builders for different
trading agent personalities and strategies.

Personalities:
- Superforecaster: Systematic probabilistic reasoning
- Aggressive: High conviction, larger positions
- Conservative: Risk-averse, smaller positions
- Contrarian: Fades crowd sentiment
"""

from src.agent.prompts.personalities import (
    SUPERFORECASTER_PROMPT,
    AGGRESSIVE_PROMPT,
    CONSERVATIVE_PROMPT,
    CONTRARIAN_PROMPT,
    get_personality_prompt,
)
from src.agent.prompts.builder import (
    PromptBuilder,
    build_trading_agent_prompt,
)
from src.agent.prompts.templates import (
    TRADING_CYCLE_PROMPT,
    MARKET_ANALYSIS_PROMPT,
    POSITION_REVIEW_PROMPT,
    NEWS_ANALYSIS_PROMPT,
    RISK_CHECK_PROMPT,
    format_prompt,
)

__all__ = [
    # Personalities
    "SUPERFORECASTER_PROMPT",
    "AGGRESSIVE_PROMPT",
    "CONSERVATIVE_PROMPT",
    "CONTRARIAN_PROMPT",
    "get_personality_prompt",
    # Builder
    "PromptBuilder",
    "build_trading_agent_prompt",
    # Templates
    "TRADING_CYCLE_PROMPT",
    "MARKET_ANALYSIS_PROMPT",
    "POSITION_REVIEW_PROMPT",
    "NEWS_ANALYSIS_PROMPT",
    "RISK_CHECK_PROMPT",
    "format_prompt",
]
