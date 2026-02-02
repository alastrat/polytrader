"""
Agent Scheduler - Automated trade cycle execution.

Runs trading cycles on configurable schedules:
- Full trade cycles at regular intervals
- Position reviews between cycles
- Risk checks before trading

Uses APScheduler for background task management.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from src.agent.trade_cycle import TradeCycleRunner
from src.config import settings

logger = logging.getLogger(__name__)


class AgentScheduler:
    """
    Manages scheduled execution of agent trade cycles.

    Schedules:
    - Trade cycles: Default every 4 hours
    - Position reviews: Every 2 hours between cycles
    - Risk checks: Before each trade cycle

    Can be configured per-agent or use defaults.
    """

    def __init__(self):
        self._running_agents: dict[UUID, dict] = {}
        self._tasks: dict[UUID, asyncio.Task] = {}
        self._shutdown = False

    async def start_agent(
        self,
        agent_id: UUID,
        bot_id: UUID,
        personality: str = "superforecaster",
        trade_interval_hours: float = 4.0,
        review_interval_hours: float = 2.0,
        run_immediately: bool = True,
    ):
        """
        Start scheduled execution for an agent.

        Args:
            agent_id: Agent to schedule
            bot_id: Associated bot
            personality: Trading personality
            trade_interval_hours: Hours between trade cycles
            review_interval_hours: Hours between position reviews
            run_immediately: If True, run first cycle immediately
        """
        if agent_id in self._running_agents:
            logger.warning(f"Agent {agent_id} already scheduled")
            return

        self._running_agents[agent_id] = {
            "bot_id": bot_id,
            "personality": personality,
            "trade_interval": trade_interval_hours,
            "review_interval": review_interval_hours,
            "started_at": datetime.utcnow(),
            "last_trade_cycle": None,
            "last_review": None,
            "cycles_completed": 0,
        }

        # Start the scheduling loop
        task = asyncio.create_task(
            self._run_schedule_loop(
                agent_id,
                bot_id,
                personality,
                trade_interval_hours,
                review_interval_hours,
                run_immediately,
            )
        )
        self._tasks[agent_id] = task

        logger.info(
            f"Started scheduler for agent {agent_id}: "
            f"trade every {trade_interval_hours}h, review every {review_interval_hours}h"
        )

    async def stop_agent(self, agent_id: UUID):
        """Stop scheduled execution for an agent."""
        if agent_id not in self._running_agents:
            logger.warning(f"Agent {agent_id} not currently scheduled")
            return

        # Cancel the task
        if agent_id in self._tasks:
            self._tasks[agent_id].cancel()
            try:
                await self._tasks[agent_id]
            except asyncio.CancelledError:
                pass
            del self._tasks[agent_id]

        del self._running_agents[agent_id]
        logger.info(f"Stopped scheduler for agent {agent_id}")

    async def stop_all(self):
        """Stop all scheduled agents."""
        self._shutdown = True
        agent_ids = list(self._running_agents.keys())
        for agent_id in agent_ids:
            await self.stop_agent(agent_id)
        logger.info("All agent schedulers stopped")

    def get_status(self, agent_id: UUID) -> Optional[dict]:
        """Get scheduling status for an agent."""
        if agent_id not in self._running_agents:
            return None

        info = self._running_agents[agent_id].copy()
        info["agent_id"] = str(agent_id)

        # Calculate next cycle times
        if info["last_trade_cycle"]:
            next_trade = info["last_trade_cycle"] + timedelta(hours=info["trade_interval"])
            info["next_trade_cycle"] = next_trade.isoformat()

        if info["last_review"]:
            next_review = info["last_review"] + timedelta(hours=info["review_interval"])
            info["next_review"] = next_review.isoformat()

        return info

    def list_scheduled_agents(self) -> list[dict]:
        """List all scheduled agents."""
        return [
            self.get_status(agent_id)
            for agent_id in self._running_agents
        ]

    async def _run_schedule_loop(
        self,
        agent_id: UUID,
        bot_id: UUID,
        personality: str,
        trade_interval_hours: float,
        review_interval_hours: float,
        run_immediately: bool,
    ):
        """Main scheduling loop for an agent."""
        runner = TradeCycleRunner(
            agent_id=agent_id,
            bot_id=bot_id,
            personality=personality,
        )

        # Track last execution times
        last_trade = datetime.utcnow() if not run_immediately else None
        last_review = datetime.utcnow()

        trade_interval = timedelta(hours=trade_interval_hours)
        review_interval = timedelta(hours=review_interval_hours)

        # Run immediately if requested
        if run_immediately:
            logger.info(f"Running initial trade cycle for agent {agent_id}")
            await self._execute_trade_cycle(agent_id, runner)
            last_trade = datetime.utcnow()
            self._running_agents[agent_id]["last_trade_cycle"] = last_trade

        while not self._shutdown and agent_id in self._running_agents:
            try:
                now = datetime.utcnow()

                # Check if it's time for a trade cycle
                if last_trade is None or (now - last_trade) >= trade_interval:
                    # Run risk check first
                    logger.info(f"Running pre-trade risk check for agent {agent_id}")
                    await runner.run_risk_check()

                    # Then trade cycle
                    logger.info(f"Running scheduled trade cycle for agent {agent_id}")
                    await self._execute_trade_cycle(agent_id, runner)

                    last_trade = datetime.utcnow()
                    self._running_agents[agent_id]["last_trade_cycle"] = last_trade
                    self._running_agents[agent_id]["cycles_completed"] += 1

                # Check if it's time for a position review (between trade cycles)
                elif (now - last_review) >= review_interval:
                    logger.info(f"Running position review for agent {agent_id}")
                    await runner.run_position_review()

                    last_review = datetime.utcnow()
                    self._running_agents[agent_id]["last_review"] = last_review

                # Sleep before checking again (check every minute)
                await asyncio.sleep(60)

            except asyncio.CancelledError:
                logger.info(f"Scheduler cancelled for agent {agent_id}")
                break
            except Exception as e:
                logger.error(f"Error in scheduler loop for agent {agent_id}: {e}")
                # Sleep before retrying
                await asyncio.sleep(300)  # 5 minutes on error

    async def _execute_trade_cycle(
        self,
        agent_id: UUID,
        runner: TradeCycleRunner,
    ):
        """Execute a trade cycle with error handling."""
        try:
            result = await runner.run_full_cycle()

            logger.info(
                f"Trade cycle completed for agent {agent_id}: "
                f"{result.get('trades_executed', 0)} trades, "
                f"{result.get('duration_seconds', 0):.1f}s"
            )

            return result

        except Exception as e:
            logger.error(f"Trade cycle failed for agent {agent_id}: {e}")
            return {"error": str(e)}


# Global scheduler instance
scheduler = AgentScheduler()


async def start_scheduler():
    """Initialize the scheduler (called on app startup)."""
    logger.info("Agent scheduler initialized")


async def stop_scheduler():
    """Stop the scheduler (called on app shutdown)."""
    await scheduler.stop_all()
    logger.info("Agent scheduler stopped")
