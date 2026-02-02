"""
Agent database model.

Agents are AI-powered trading assistants attached to bots.
Each agent has:
- LLM configuration (provider, model)
- Personality/strategy type
- Session management

Memory is stored in files (JSONL + Markdown), not in the database.
This keeps the source of truth in the agent's own memory system.
"""

from sqlalchemy import Boolean, Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class Agent(BaseModel):
    """
    AI Trading Agent configuration.

    Each bot can have multiple agents with different configurations
    to compare their performance.
    """

    __tablename__ = "agents"

    # Relationships
    bot_id = Column(UUID(as_uuid=True), ForeignKey("bot_configs.id"), nullable=False)
    name = Column(String(100), nullable=False)

    # LLM Configuration
    llm_provider = Column(String(50), default="openai", nullable=False)
    llm_model = Column(String(100), default="gpt-4-turbo", nullable=False)

    # Personality determines the agent's trading style and prompts
    # Options: superforecaster, aggressive, conservative, contrarian
    personality = Column(String(50), default="superforecaster", nullable=False)

    # Custom system prompt additions (optional)
    custom_instructions = Column(Text, nullable=True)

    # Configuration JSON for additional settings
    config = Column(JSONB, default=dict, nullable=False)

    # State
    is_active = Column(Boolean, default=False, nullable=False)
    current_session_id = Column(String(100), nullable=True)

    # Relationships
    bot = relationship("BotConfig", back_populates="agents")

    def __repr__(self) -> str:
        return (
            f"<Agent(id={self.id}, name={self.name}, "
            f"provider={self.llm_provider}, model={self.llm_model})>"
        )

    @property
    def data_path(self) -> str:
        """Get the path to this agent's data directory."""
        import os
        base_dir = os.getenv("AGENT_DATA_DIR", "data/agents")
        return f"{base_dir}/{self.id}"

    @property
    def display_model(self) -> str:
        """Get a display-friendly model name."""
        model_map = {
            "gpt-4-turbo": "GPT-4 Turbo",
            "gpt-4": "GPT-4",
            "gpt-3.5-turbo": "GPT-3.5",
            "claude-3-opus-20240229": "Claude 3 Opus",
            "claude-3-sonnet-20240229": "Claude 3 Sonnet",
            "claude-3-haiku-20240307": "Claude 3 Haiku",
            "claude-3-5-sonnet-20241022": "Claude 3.5 Sonnet",
        }
        return model_map.get(self.llm_model, self.llm_model)

    @property
    def personality_description(self) -> str:
        """Get a description of the agent's personality."""
        descriptions = {
            "superforecaster": (
                "Uses systematic forecasting methodology with base rates, "
                "factor analysis, and probabilistic thinking."
            ),
            "aggressive": (
                "Takes larger positions with higher conviction. "
                "Seeks high-reward opportunities."
            ),
            "conservative": (
                "Prioritizes capital preservation. Takes smaller positions "
                "with higher confidence thresholds."
            ),
            "contrarian": (
                "Looks for mispricings where market sentiment diverges "
                "from fundamentals."
            ),
        }
        return descriptions.get(self.personality, "Custom trading personality.")
