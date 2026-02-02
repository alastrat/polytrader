"""
Gateway Server - The Coordinator.

Routes messages to the correct session and handles multiple overlapping
requests via lane-based queuing. This is the heart of the agent system.

Based on Clawdbot architecture:
- Session Router: Routes messages to correct agent session
- Lane Queue: Control layer for sessions (serial execution per agent)
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Callable, Optional
from uuid import UUID

from src.agent.gateway.queue import LaneQueue, Task

logger = logging.getLogger(__name__)


class AgentSession:
    """Represents an active agent session."""

    def __init__(self, agent_id: UUID, session_id: str):
        self.agent_id = agent_id
        self.session_id = session_id
        self.is_active = True
        self.last_activity = asyncio.get_event_loop().time()

    def touch(self):
        """Update last activity timestamp."""
        self.last_activity = asyncio.get_event_loop().time()


class GatewayServer:
    """
    The coordinator - routes messages to correct sessions.

    Handles multiple overlapping requests via lane-based queuing.
    Each agent has its own lane, ensuring serial execution per agent
    while allowing concurrent execution across different agents.
    """

    def __init__(self):
        self.queue = LaneQueue()
        self.active_sessions: dict[UUID, AgentSession] = {}
        self._lock = asyncio.Lock()
        self._db_session_factory: Optional[Callable] = None
        self._polymarket_client: Optional[Any] = None
        # Cache of agent_id -> bot_id mappings
        self._agent_bot_map: dict[UUID, UUID] = {}

    def configure(
        self,
        db_session_factory: Optional[Callable] = None,
        polymarket_client: Optional[Any] = None,
    ):
        """
        Configure gateway with dependencies.

        Call this at application startup to inject the database
        session factory and Polymarket client.
        """
        self._db_session_factory = db_session_factory
        self._polymarket_client = polymarket_client
        logger.info("Gateway configured with dependencies")

    async def handle_request(
        self,
        agent_id: UUID,
        message: str,
        channel: str = "api",
        session_id: Optional[str] = None,
        bot_id: Optional[UUID] = None,
    ) -> str:
        """
        Route request to agent's lane for serial processing.

        Args:
            agent_id: The agent to handle the request
            message: The user message
            channel: Source channel (api, cron, websocket, etc.)
            session_id: Optional session ID (auto-generated if not provided)
            bot_id: Bot ID for trading operations (fetched if not provided)

        Returns:
            The agent's response
        """
        # Get or create session
        session = await self._get_or_create_session(agent_id, session_id)
        session.touch()

        # Cache bot_id if provided
        if bot_id:
            self._agent_bot_map[agent_id] = bot_id

        # Create task for the lane queue
        task = Task(
            id=f"{agent_id}-{asyncio.get_event_loop().time()}",
            agent_id=agent_id,
            func=self._execute_turn,
            args=(agent_id, message, channel, session.session_id),
            kwargs={},
        )

        logger.info(
            f"Request from channel '{channel}' for agent {agent_id}, "
            f"session {session.session_id}"
        )

        # Enqueue and wait for result (runs in agent's lane)
        return await self.queue.enqueue(task)

    async def _get_or_create_session(
        self, agent_id: UUID, session_id: Optional[str] = None
    ) -> AgentSession:
        """Get existing session or create new one."""
        async with self._lock:
            if agent_id in self.active_sessions:
                session = self.active_sessions[agent_id]
                # Update session_id if provided
                if session_id:
                    session.session_id = session_id
                return session

            # Create new session
            if not session_id:
                import time
                session_id = f"session-{int(time.time() * 1000)}"

            session = AgentSession(agent_id, session_id)
            self.active_sessions[agent_id] = session

            logger.info(f"Created new session {session_id} for agent {agent_id}")
            return session

    async def _execute_turn(
        self,
        agent_id: UUID,
        message: str,
        channel: str,
        session_id: str,
    ) -> str:
        """
        Execute a single agent turn.

        This runs inside the agent's lane, so it's guaranteed
        to execute serially with respect to other turns for
        the same agent.
        """
        # Import here to avoid circular imports
        from src.agent.runner import AgentRunner

        # Get bot_id from cache or fetch it
        bot_id = await self._get_bot_id(agent_id)

        runner = AgentRunner(
            agent_id=agent_id,
            bot_id=bot_id,
            session_id=session_id,
            db_session_factory=self._db_session_factory,
            polymarket_client=self._polymarket_client,
        )
        return await runner.run(message, channel)

    async def _get_bot_id(self, agent_id: UUID) -> UUID:
        """Get bot_id for an agent, fetching from DB if needed."""
        if agent_id in self._agent_bot_map:
            return self._agent_bot_map[agent_id]

        # Fetch from database
        if self._db_session_factory:
            try:
                from sqlalchemy import select
                from src.db.models import Agent

                async with self._db_session_factory() as db:
                    result = await db.execute(
                        select(Agent.bot_id).where(Agent.id == agent_id)
                    )
                    bot_id = result.scalar_one_or_none()

                    if bot_id:
                        self._agent_bot_map[agent_id] = bot_id
                        return bot_id
            except Exception as e:
                logger.warning(f"Failed to fetch bot_id for agent {agent_id}: {e}")

        # Fallback: use agent_id as bot_id (for testing)
        logger.warning(f"Using agent_id as bot_id fallback for {agent_id}")
        return agent_id

    def get_session(self, agent_id: UUID) -> Optional[AgentSession]:
        """Get active session for an agent."""
        return self.active_sessions.get(agent_id)

    async def end_session(self, agent_id: UUID):
        """End an agent's session."""
        async with self._lock:
            if agent_id in self.active_sessions:
                session = self.active_sessions.pop(agent_id)
                session.is_active = False
                logger.info(f"Ended session {session.session_id} for agent {agent_id}")

    def get_queue_status(self, agent_id: UUID) -> dict:
        """Get queue status for an agent."""
        return {
            "queue_length": self.queue.get_queue_length(agent_id),
            "active_task": self.queue.get_active_task(agent_id),
            "has_session": agent_id in self.active_sessions,
        }

    async def shutdown(self):
        """Gracefully shutdown the gateway server."""
        logger.info("Shutting down gateway server...")

        # End all sessions
        async with self._lock:
            for agent_id in list(self.active_sessions.keys()):
                await self.end_session(agent_id)

        # Shutdown queue
        await self.queue.shutdown()

        logger.info("Gateway server shutdown complete")


# Global gateway instance
gateway = GatewayServer()
