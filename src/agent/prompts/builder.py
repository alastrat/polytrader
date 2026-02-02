"""
Dynamic Prompt Builder.

Assembles the complete system prompt from:
- Personality base prompt
- Bot configuration
- Available tools
- Memory context
- Custom instructions
"""

from datetime import datetime
from typing import Any, Optional

from src.agent.prompts.personalities import get_personality_prompt


class PromptBuilder:
    """
    Dynamically builds system prompts for trading agents.

    Combines:
    1. Personality-specific base prompt
    2. Bot configuration (capital, mode, limits)
    3. Available tools descriptions
    4. Relevant memory context
    5. Custom instructions
    """

    def __init__(
        self,
        personality: str = "superforecaster",
        agent_name: str = "Trading Agent",
    ):
        self.personality = personality
        self.agent_name = agent_name

    def build(
        self,
        bot_config: Optional[dict] = None,
        tools: Optional[list] = None,
        memory_context: Optional[str] = None,
        custom_instructions: Optional[str] = None,
    ) -> str:
        """
        Build the complete system prompt.

        Args:
            bot_config: Bot configuration with capital, mode, limits
            tools: List of available tools
            memory_context: Relevant memory excerpts
            custom_instructions: User-provided custom instructions

        Returns:
            Complete system prompt string
        """
        parts = []

        # 1. Identity and date
        parts.append(self._build_identity_section())

        # 2. Personality base prompt
        parts.append(get_personality_prompt(self.personality))

        # 3. Bot configuration
        if bot_config:
            parts.append(self._build_config_section(bot_config))

        # 4. Available tools
        if tools:
            parts.append(self._build_tools_section(tools))

        # 5. Memory context
        if memory_context:
            parts.append(self._build_memory_section(memory_context))

        # 6. Custom instructions
        if custom_instructions:
            parts.append(self._build_custom_section(custom_instructions))

        # 7. Operating guidelines
        parts.append(self._build_guidelines_section())

        return "\n\n".join(parts)

    def _build_identity_section(self) -> str:
        """Build identity and date context."""
        now = datetime.utcnow()
        return f"""# {self.agent_name}

**Current Date/Time (UTC):** {now.strftime('%Y-%m-%d %H:%M')}
**Personality:** {self.personality.title()}"""

    def _build_config_section(self, config: dict) -> str:
        """Build bot configuration section."""
        capital = config.get("capital", config.get("current_capital", "Unknown"))
        mode = config.get("mode", "paper")
        max_drawdown = config.get("max_drawdown_pct", config.get("max_drawdown", 20))
        max_position = config.get("max_position_pct", 10)

        mode_warning = ""
        if mode == "live":
            mode_warning = "\n**WARNING: Live trading enabled - real money at risk!**"

        return f"""## Trading Configuration

- **Available Capital:** ${capital:,.2f} USDC
- **Trading Mode:** {mode.upper()}{mode_warning}
- **Maximum Drawdown:** {max_drawdown}%
- **Maximum Position Size:** {max_position}% of capital
- **Risk Level:** {"High" if mode == "live" else "Paper trading - no real risk"}"""

    def _build_tools_section(self, tools: list) -> str:
        """Build available tools section."""
        tool_descriptions = []

        for tool in tools:
            if hasattr(tool, 'name') and hasattr(tool, 'description'):
                tool_descriptions.append(f"- **{tool.name}**: {tool.description}")
            elif isinstance(tool, dict):
                name = tool.get('name', tool.get('function', {}).get('name', 'Unknown'))
                desc = tool.get('description', tool.get('function', {}).get('description', ''))
                tool_descriptions.append(f"- **{name}**: {desc}")

        if not tool_descriptions:
            return ""

        return f"""## Available Tools

You have access to the following tools to gather information and execute actions:

{chr(10).join(tool_descriptions)}

Use tools proactively to gather information before making decisions. Always explain your reasoning before executing trades."""

    def _build_memory_section(self, memory_context: str) -> str:
        """Build memory context section."""
        if not memory_context.strip():
            return ""

        return f"""## Relevant Memory

The following information from your memory may be relevant:

{memory_context}

Consider this context when making decisions, but also search for additional information if needed."""

    def _build_custom_section(self, instructions: str) -> str:
        """Build custom instructions section."""
        return f"""## Custom Instructions

{instructions}"""

    def _build_guidelines_section(self) -> str:
        """Build operating guidelines section."""
        return """## Operating Guidelines

### Communication
- Always explain your reasoning before making decisions
- Be explicit about confidence levels (use percentages)
- Acknowledge uncertainties and alternative viewpoints
- Update the user on how new information changes your view

### Trading
- Use tools to gather information before trading
- Only trade when you have genuine edge
- Size positions according to confidence and risk limits
- Document every trade decision in memory

### Memory Management
- Save important insights to memory for future reference
- Update your market analysis when new information arrives
- Record trade outcomes and lessons learned
- Search your memory before analyzing markets you've seen before

### Risk Management
- Never exceed position size limits
- Monitor total portfolio exposure
- Cut losses when your thesis is invalidated
- Don't chase trades or act on FOMO"""


def build_trading_agent_prompt(
    agent_name: str = "Trading Agent",
    personality: str = "superforecaster",
    memory_context: str = "",
    tools: Optional[list] = None,
    bot_config: Optional[dict] = None,
    custom_instructions: Optional[str] = None,
) -> str:
    """
    Convenience function to build a trading agent prompt.

    Args:
        agent_name: Name of the agent
        personality: Trading personality type
        memory_context: Relevant memory excerpts
        tools: List of available tools
        bot_config: Bot configuration dict
        custom_instructions: Optional custom instructions

    Returns:
        Complete system prompt string
    """
    builder = PromptBuilder(
        personality=personality,
        agent_name=agent_name,
    )

    return builder.build(
        bot_config=bot_config,
        tools=tools,
        memory_context=memory_context,
        custom_instructions=custom_instructions,
    )
