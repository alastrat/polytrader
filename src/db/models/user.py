"""User model."""

from sqlalchemy import Column, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.db.models.base import BaseModel


class User(BaseModel):
    """User account with wallet information."""

    __tablename__ = "users"

    wallet_address = Column(String(42), unique=True, nullable=False, index=True)
    encrypted_private_key = Column(Text, nullable=True)
    settings = Column(JSONB, default=dict, nullable=False)

    # Relationships
    bots = relationship("BotConfig", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, wallet={self.wallet_address[:10]}...)>"
