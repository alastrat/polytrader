"""Strategy registry for managing available strategies."""

from typing import Any, Optional, Type
from uuid import UUID
from decimal import Decimal
import logging

from src.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class StrategyRegistry:
    """Registry for managing strategy types and instances."""

    _strategies: dict[str, Type[BaseStrategy]] = {}
    _instances: dict[UUID, BaseStrategy] = {}

    @classmethod
    def register(cls, strategy_type: str, strategy_class: Type[BaseStrategy]) -> None:
        """
        Register a strategy type.

        Args:
            strategy_type: Unique identifier for the strategy type
            strategy_class: The strategy class to register
        """
        cls._strategies[strategy_type.lower()] = strategy_class
        logger.info(f"Registered strategy type: {strategy_type}")

    @classmethod
    def get_strategy_class(cls, strategy_type: str) -> Optional[Type[BaseStrategy]]:
        """Get a strategy class by type."""
        return cls._strategies.get(strategy_type.lower())

    @classmethod
    def create_instance(
        cls,
        strategy_type: str,
        strategy_id: UUID,
        parameters: dict[str, Any],
        allocation_pct: Decimal,
    ) -> Optional[BaseStrategy]:
        """
        Create a new strategy instance.

        Args:
            strategy_type: The type of strategy to create
            strategy_id: Unique identifier for the instance
            parameters: Strategy-specific parameters
            allocation_pct: Portfolio allocation percentage

        Returns:
            Strategy instance or None if type not found
        """
        strategy_class = cls.get_strategy_class(strategy_type)
        if not strategy_class:
            logger.error(f"Unknown strategy type: {strategy_type}")
            return None

        instance = strategy_class(
            strategy_id=strategy_id,
            parameters=parameters,
            allocation_pct=allocation_pct,
        )
        cls._instances[strategy_id] = instance
        logger.info(f"Created strategy instance: {strategy_type} ({strategy_id})")
        return instance

    @classmethod
    def get_instance(cls, strategy_id: UUID) -> Optional[BaseStrategy]:
        """Get a strategy instance by ID."""
        return cls._instances.get(strategy_id)

    @classmethod
    def remove_instance(cls, strategy_id: UUID) -> bool:
        """Remove a strategy instance."""
        if strategy_id in cls._instances:
            del cls._instances[strategy_id]
            logger.info(f"Removed strategy instance: {strategy_id}")
            return True
        return False

    @classmethod
    def list_types(cls) -> list[str]:
        """List all registered strategy types."""
        return list(cls._strategies.keys())

    @classmethod
    def list_instances(cls) -> list[BaseStrategy]:
        """List all active strategy instances."""
        return list(cls._instances.values())

    @classmethod
    def get_type_info(cls, strategy_type: str) -> Optional[dict[str, Any]]:
        """Get information about a strategy type."""
        strategy_class = cls.get_strategy_class(strategy_type)
        if not strategy_class:
            return None

        # Create temp instance to get metadata
        from uuid import uuid4

        temp = strategy_class(
            strategy_id=uuid4(),
            parameters={},
            allocation_pct=Decimal("10"),
        )

        return {
            "type": strategy_type,
            "name": temp.name,
            "description": temp.description,
            "default_parameters": temp.get_default_parameters(),
            "required_data": temp.get_required_data(),
        }


def register_strategy(strategy_type: str):
    """Decorator to register a strategy class."""

    def decorator(cls: Type[BaseStrategy]) -> Type[BaseStrategy]:
        StrategyRegistry.register(strategy_type, cls)
        return cls

    return decorator
