"""
Task-specific prompt templates for trading operations.

These templates define structured prompts for common trading tasks
that the agent performs autonomously or on request.
"""

TRADING_CYCLE_PROMPT = """Execute one complete trading cycle.

## Objective
Analyze current markets and execute your best trade opportunity based on your trading strategy.

## Steps

### 1. Review Current State
- Check your current positions using get_positions
- Review your available balance using get_balance
- Search your memory for any relevant market knowledge

### 2. Market Analysis
- Get current markets using get_markets
- Identify 2-3 interesting opportunities
- For promising markets, get detailed info using get_market_detail
- Check current prices using get_market_price

### 3. Research (if needed)
- Search for recent news on promising markets using get_news or web_search
- Check your memory for any prior analysis on these markets
- Consider any relevant current events

### 4. Decision
- Calculate your probability estimate for each opportunity
- Compare to market prices to identify edge
- Select your best opportunity (or decide to wait)

### 5. Execution
- If you have strong conviction and edge, place a trade using place_order
- Size the position according to your edge and risk tolerance
- Document your reasoning

### 6. Memory Update
- Save your analysis and decision to memory using write_memory
- Include your probability estimate, reasoning, and any learnings

## Guidelines
- Be explicit about your confidence level (e.g., "65% confident")
- Document your reasoning step by step
- Only trade when you have genuine edge
- Explain why you're passing if you don't find good opportunities"""


MARKET_ANALYSIS_PROMPT = """Analyze this prediction market in detail.

## Market: {market_question}
## Current Price: {current_price}
## End Date: {end_date}

## Analysis Framework

### 1. Understanding the Question
- What exactly needs to happen for YES to resolve?
- What are the resolution criteria?
- Are there any edge cases or ambiguities?

### 2. Base Rate Analysis
- What's the historical frequency of similar events?
- What's a reasonable prior probability?
- How does the current price compare to base rate?

### 3. Key Factors
- What are the 3-5 most important factors affecting the outcome?
- What's the current state of each factor?
- How might they change before resolution?

### 4. Information Gathering
- What information would most change your probability estimate?
- What recent news or events are relevant?
- What do experts or insiders think?

### 5. Scenario Analysis
- Best case scenario: What leads to YES?
- Worst case scenario: What leads to NO?
- Most likely scenario: What's the expected path?

### 6. Conclusion
- Your probability estimate (with confidence interval)
- Edge vs current market price
- Trade recommendation (if any)
- Key risks to your thesis"""


POSITION_REVIEW_PROMPT = """Review current positions and recommend any adjustments.

## Review Framework

### 1. Portfolio Overview
- List all open positions with current P&L
- Calculate total exposure and portfolio concentration
- Check alignment with risk limits

### 2. Individual Position Review
For each position:
- Original thesis and probability estimate
- Current market price vs entry price
- Has anything changed that affects your thesis?
- Is the position still justified?

### 3. Market Check
- Any new information affecting open positions?
- Have resolution probabilities shifted?
- Any positions approaching resolution?

### 4. Recommendations
- Positions to add to (thesis strengthened)
- Positions to reduce (thesis weakened)
- Positions to close (thesis invalidated or resolved)
- Stop-loss triggers to set

### 5. Memory Update
- Document any changes to your views
- Record lessons from positions that worked/didn't work"""


NEWS_ANALYSIS_PROMPT = """Analyze recent news for trading implications.

## News Topic: {topic}

## Analysis Framework

### 1. Summary
- What are the key facts?
- What sources are reporting this?
- How reliable is the information?

### 2. Market Implications
- Which prediction markets does this affect?
- Direction of impact (bullish/bearish for YES)?
- Magnitude of impact (minor/significant/major)?

### 3. Timing
- Is this information already priced in?
- How quickly will the market react?
- Is there an opportunity to act first?

### 4. Counter-Considerations
- Why might this not matter?
- What are alternative interpretations?
- Is this being over/under-weighted by the market?

### 5. Action Items
- Specific trades to consider
- Markets to monitor
- Information to track"""


RISK_CHECK_PROMPT = """Perform a portfolio risk assessment.

## Risk Checklist

### 1. Position Concentration
- Largest individual position: ___% of portfolio
- Are any positions too large?
- Recommendation:

### 2. Correlated Exposures
- Are multiple positions correlated?
- What scenarios would hurt multiple positions?
- Diversification score:

### 3. Liquidity Risk
- Total value in illiquid positions:
- Can all positions be exited if needed?
- Any positions near resolution with large size?

### 4. Drawdown Status
- Current drawdown from peak: ___%
- Maximum allowed drawdown: ___%
- Buffer remaining: ___%

### 5. Time Exposure
- Positions expiring this week:
- Positions expiring this month:
- Any urgent attention needed?

### 6. Overall Assessment
- Risk level: LOW / MEDIUM / HIGH
- Actions needed:
- Positions to adjust:"""


def format_prompt(template: str, **kwargs) -> str:
    """
    Format a prompt template with provided values.

    Args:
        template: The prompt template string
        **kwargs: Values to substitute into the template

    Returns:
        Formatted prompt string
    """
    try:
        return template.format(**kwargs)
    except KeyError as e:
        # Return template with unfilled placeholders noted
        return template + f"\n\n[Note: Missing value for {e}]"
