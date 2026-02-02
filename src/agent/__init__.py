"""
Agent service module for long-running AI trading agents.

Architecture based on:
- Cognition's "Don't Build Multi-Agents" principles
- Single agent with lane-based serial execution
- Unlimited memory via JSONL sessions + Markdown files
"""

from src.agent.gateway.server import GatewayServer, gateway
from src.agent.memory.manager import MemoryManager
from src.agent.runner import AgentRunner
from src.agent.trade_cycle import TradeCycleRunner, run_trade_cycle
from src.agent.scheduler import AgentScheduler, scheduler

__all__ = [
    # Gateway
    "GatewayServer",
    "gateway",
    # Memory
    "MemoryManager",
    # Runner
    "AgentRunner",
    # Trade Cycle
    "TradeCycleRunner",
    "run_trade_cycle",
    # Scheduler
    "AgentScheduler",
    "scheduler",
]
