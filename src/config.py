"""Application configuration using pydantic-settings."""

from decimal import Decimal
from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="development")
    debug: bool = Field(default=False)
    secret_key: str = Field(default="change-me-in-production")
    log_level: str = Field(default="INFO")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/polymarket_bot"
    )
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Wallet
    wallet_private_key: Optional[str] = Field(default=None)
    wallet_address: Optional[str] = Field(default=None)
    withdrawal_address: Optional[str] = Field(default=None)

    # Polymarket
    polymarket_api_host: str = Field(default="https://clob.polymarket.com")
    polymarket_ws_host: str = Field(
        default="wss://ws-subscriptions-clob.polymarket.com"
    )

    # Polygon
    polygon_rpc_url: str = Field(
        default="https://polygon-mainnet.g.alchemy.com/v2/demo"
    )
    polygon_chain_id: int = Field(default=137)
    max_gas_price_gwei: int = Field(default=100)
    gas_price_multiplier: float = Field(default=1.1)

    # AI/ML
    openai_api_key: Optional[str] = Field(default=None)
    anthropic_api_key: Optional[str] = Field(default=None)
    groq_api_key: Optional[str] = Field(default=None)
    news_api_key: Optional[str] = Field(default=None)

    # Agent Configuration
    agent_data_dir: str = Field(default="data/agents")
    default_llm_provider: str = Field(default="groq")
    default_llm_model: str = Field(default="llama-3.3-70b-versatile")
    agent_max_turns: int = Field(default=20)

    # Notifications
    telegram_bot_token: Optional[str] = Field(default=None)
    telegram_chat_id: Optional[str] = Field(default=None)
    discord_webhook_url: Optional[str] = Field(default=None)

    # Trading Limits
    max_position_size_pct: Decimal = Field(default=Decimal("10"))
    max_total_exposure_pct: Decimal = Field(default=Decimal("80"))
    max_single_market_pct: Decimal = Field(default=Decimal("20"))
    max_drawdown_pct: Decimal = Field(default=Decimal("20"))
    daily_loss_limit_pct: Decimal = Field(default=Decimal("10"))
    min_capital_usd: Decimal = Field(default=Decimal("5"))

    # Profit Management
    profit_withdrawal_pct: Decimal = Field(default=Decimal("50"))
    withdrawal_frequency: str = Field(default="weekly")
    min_withdrawal_usd: Decimal = Field(default=Decimal("1.0"))
    reserve_pct: Decimal = Field(default=Decimal("50"))

    # Celery
    celery_broker_url: str = Field(default="redis://localhost:6379/1")
    celery_result_backend: str = Field(default="redis://localhost:6379/2")

    @field_validator("max_position_size_pct", "max_total_exposure_pct", mode="before")
    @classmethod
    def convert_to_decimal(cls, v: any) -> Decimal:
        """Convert string/int/float to Decimal."""
        if isinstance(v, Decimal):
            return v
        return Decimal(str(v))

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.app_env.lower() == "production"

    @property
    def effective_withdrawal_address(self) -> Optional[str]:
        """Get the effective withdrawal address."""
        return self.withdrawal_address or self.wallet_address


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
