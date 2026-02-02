"""
Agent API endpoints.

Provides endpoints for:
- Creating and managing agents
- Sending messages to agents
- Viewing agent memory and sessions
- Running autonomous trade cycles
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.db.models import Agent, BotConfig
from src.agent.gateway import gateway
from src.agent.memory import MemoryManager
from src.agent.trade_cycle import TradeCycleRunner
from src.agent.scheduler import scheduler

logger = logging.getLogger(__name__)
router = APIRouter()


# ==================== Schemas ====================

class AgentCreate(BaseModel):
    """Schema for creating an agent."""

    name: str = Field(..., min_length=1, max_length=100)
    llm_provider: str = Field(default="openai")
    llm_model: str = Field(default="gpt-4-turbo")
    personality: str = Field(default="superforecaster")
    custom_instructions: Optional[str] = None


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    personality: Optional[str] = None
    custom_instructions: Optional[str] = None
    is_active: Optional[bool] = None


class AgentResponse(BaseModel):
    """Schema for agent response."""

    id: UUID
    bot_id: UUID
    name: str
    llm_provider: str
    llm_model: str
    personality: str
    custom_instructions: Optional[str]
    is_active: bool
    current_session_id: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class MessageInput(BaseModel):
    """Schema for sending a message to an agent."""

    content: str = Field(..., min_length=1)
    session_id: Optional[str] = None


class MessageResponse(BaseModel):
    """Schema for message response."""

    response: str
    session_id: str
    turns_used: int = 1


class MemoryResponse(BaseModel):
    """Schema for memory response."""

    files: dict[str, str]
    total_files: int


class SessionSummary(BaseModel):
    """Schema for session summary."""

    session_id: str
    turns: int
    tool_calls: int
    started_at: Optional[str]
    last_activity: Optional[str]


# ==================== Endpoints ====================

@router.get("/")
async def list_agents(
    bot_id: Optional[UUID] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
) -> list[AgentResponse]:
    """List all agents, optionally filtered by bot."""
    query = select(Agent)

    if bot_id:
        query = query.where(Agent.bot_id == bot_id)
    if is_active is not None:
        query = query.where(Agent.is_active == is_active)

    result = await db.execute(query)
    agents = result.scalars().all()

    return [
        AgentResponse(
            id=agent.id,
            bot_id=agent.bot_id,
            name=agent.name,
            llm_provider=agent.llm_provider,
            llm_model=agent.llm_model,
            personality=agent.personality,
            custom_instructions=agent.custom_instructions,
            is_active=agent.is_active,
            current_session_id=agent.current_session_id,
            created_at=agent.created_at.isoformat(),
            updated_at=agent.updated_at.isoformat(),
        )
        for agent in agents
    ]


@router.post("/bots/{bot_id}/agents", status_code=status.HTTP_201_CREATED)
async def create_agent(
    bot_id: UUID,
    data: AgentCreate,
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Create a new agent for a bot."""
    # Verify bot exists
    result = await db.execute(select(BotConfig).where(BotConfig.id == bot_id))
    bot = result.scalar_one_or_none()

    if not bot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bot {bot_id} not found",
        )

    # Validate provider/model
    valid_providers = ["openai", "anthropic"]
    if data.llm_provider not in valid_providers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid provider. Must be one of: {valid_providers}",
        )

    valid_personalities = ["superforecaster", "aggressive", "conservative", "contrarian"]
    if data.personality not in valid_personalities:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid personality. Must be one of: {valid_personalities}",
        )

    # Create agent
    agent = Agent(
        bot_id=bot_id,
        name=data.name,
        llm_provider=data.llm_provider,
        llm_model=data.llm_model,
        personality=data.personality,
        custom_instructions=data.custom_instructions,
    )

    db.add(agent)
    await db.commit()
    await db.refresh(agent)

    logger.info(f"Created agent {agent.id} for bot {bot_id}")

    return AgentResponse(
        id=agent.id,
        bot_id=agent.bot_id,
        name=agent.name,
        llm_provider=agent.llm_provider,
        llm_model=agent.llm_model,
        personality=agent.personality,
        custom_instructions=agent.custom_instructions,
        is_active=agent.is_active,
        current_session_id=agent.current_session_id,
        created_at=agent.created_at.isoformat(),
        updated_at=agent.updated_at.isoformat(),
    )


@router.get("/{agent_id}")
async def get_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Get agent details."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    return AgentResponse(
        id=agent.id,
        bot_id=agent.bot_id,
        name=agent.name,
        llm_provider=agent.llm_provider,
        llm_model=agent.llm_model,
        personality=agent.personality,
        custom_instructions=agent.custom_instructions,
        is_active=agent.is_active,
        current_session_id=agent.current_session_id,
        created_at=agent.created_at.isoformat(),
        updated_at=agent.updated_at.isoformat(),
    )


@router.patch("/{agent_id}")
async def update_agent(
    agent_id: UUID,
    data: AgentUpdate,
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Update agent configuration."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)

    await db.commit()
    await db.refresh(agent)

    return AgentResponse(
        id=agent.id,
        bot_id=agent.bot_id,
        name=agent.name,
        llm_provider=agent.llm_provider,
        llm_model=agent.llm_model,
        personality=agent.personality,
        custom_instructions=agent.custom_instructions,
        is_active=agent.is_active,
        current_session_id=agent.current_session_id,
        created_at=agent.created_at.isoformat(),
        updated_at=agent.updated_at.isoformat(),
    )


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete an agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    await db.delete(agent)
    await db.commit()

    logger.info(f"Deleted agent {agent_id}")


# ==================== Message Endpoints ====================

@router.post("/{agent_id}/message")
async def send_message(
    agent_id: UUID,
    data: MessageInput,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Send a message to the agent.

    Routes through Gateway Server for serial execution within
    the agent's lane.
    """
    # Verify agent exists and get bot_id
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    try:
        response = await gateway.handle_request(
            agent_id=agent_id,
            message=data.content,
            channel="api",
            session_id=data.session_id,
            bot_id=agent.bot_id,
        )

        # Get current session
        session = gateway.get_session(agent_id)
        session_id = session.session_id if session else "unknown"

        return MessageResponse(
            response=response,
            session_id=session_id,
            turns_used=1,  # TODO: Get actual turns from response
        )

    except Exception as e:
        logger.error(f"Message handling failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


class TradeCycleResponse(BaseModel):
    """Schema for trade cycle response."""

    response: str
    session_id: str
    trades_executed: int = 0
    markets_analyzed: int = 0
    passed: bool = False
    duration_seconds: float = 0.0


@router.post("/{agent_id}/trade-cycle")
async def run_trade_cycle_endpoint(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> TradeCycleResponse:
    """
    Trigger one autonomous trading cycle.

    The agent:
    1. Reviews current portfolio and risk limits
    2. Scans markets for opportunities
    3. Applies personality-specific analysis
    4. Executes trades with appropriate sizing
    5. Updates memory with learnings
    """
    # Verify agent exists and is active
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    if not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent must be active to run trade cycles",
        )

    try:
        # Use TradeCycleRunner for structured execution
        runner = TradeCycleRunner(
            agent_id=agent_id,
            bot_id=agent.bot_id,
            personality=agent.personality,
        )

        cycle_result = await runner.run_full_cycle()

        session = gateway.get_session(agent_id)
        session_id = session.session_id if session else "unknown"

        return TradeCycleResponse(
            response=cycle_result.get("response", ""),
            session_id=session_id,
            trades_executed=cycle_result.get("trades_executed", 0),
            markets_analyzed=cycle_result.get("markets_analyzed", 0),
            passed=cycle_result.get("passed", False),
            duration_seconds=cycle_result.get("duration_seconds", 0.0),
        )

    except Exception as e:
        logger.error(f"Trade cycle failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/{agent_id}/position-review")
async def run_position_review_endpoint(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Run a position review cycle.

    Reviews all open positions without placing new trades.
    """
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    try:
        runner = TradeCycleRunner(
            agent_id=agent_id,
            bot_id=agent.bot_id,
            personality=agent.personality,
        )

        review_result = await runner.run_position_review()

        session = gateway.get_session(agent_id)
        session_id = session.session_id if session else "unknown"

        return MessageResponse(
            response=review_result.get("response", ""),
            session_id=session_id,
        )

    except Exception as e:
        logger.error(f"Position review failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/{agent_id}/risk-check")
async def run_risk_check_endpoint(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Run a portfolio risk assessment.

    Returns risk status without executing trades.
    """
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    try:
        runner = TradeCycleRunner(
            agent_id=agent_id,
            bot_id=agent.bot_id,
        )

        risk_result = await runner.run_risk_check()

        session = gateway.get_session(agent_id)
        session_id = session.session_id if session else "unknown"

        return MessageResponse(
            response=risk_result.get("response", ""),
            session_id=session_id,
        )

    except Exception as e:
        logger.error(f"Risk check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


# ==================== Memory Endpoints ====================

@router.get("/{agent_id}/memory")
async def get_agent_memory(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> MemoryResponse:
    """Get agent's memory files."""
    # Verify agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    memory = MemoryManager(agent_id)
    files = await memory.get_all_memories()

    return MemoryResponse(
        files=files,
        total_files=len(files),
    )


@router.get("/{agent_id}/sessions")
async def get_agent_sessions(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[SessionSummary]:
    """Get agent's session history."""
    # Verify agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    memory = MemoryManager(agent_id)
    session_ids = memory.list_sessions()

    summaries = []
    for sid in session_ids[:10]:  # Limit to 10 most recent
        summary = await memory.get_session_summary(sid)
        summaries.append(SessionSummary(
            session_id=sid,
            turns=summary.get("turns", 0),
            tool_calls=summary.get("tool_calls", 0),
            started_at=summary.get("started_at"),
            last_activity=summary.get("last_activity"),
        ))

    return summaries


@router.get("/{agent_id}/sessions/{session_id}")
async def get_session_transcript(
    agent_id: UUID,
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get full session transcript."""
    # Verify agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    memory = MemoryManager(agent_id)
    transcript = await memory.load_session(session_id)

    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session {session_id} not found",
        )

    return transcript


# ==================== Status Endpoints ====================

@router.get("/{agent_id}/status")
async def get_agent_status(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get agent's current status including queue info."""
    # Verify agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    queue_status = gateway.get_queue_status(agent_id)
    session = gateway.get_session(agent_id)

    return {
        "agent_id": str(agent_id),
        "is_active": agent.is_active,
        "current_session": session.session_id if session else None,
        "queue_length": queue_status["queue_length"],
        "active_task": queue_status["active_task"],
        "has_session": queue_status["has_session"],
    }


# ==================== Scheduler Endpoints ====================

class SchedulerConfig(BaseModel):
    """Schema for scheduler configuration."""

    trade_interval_hours: float = Field(default=4.0, ge=0.5, le=24.0)
    review_interval_hours: float = Field(default=2.0, ge=0.5, le=12.0)
    run_immediately: bool = Field(default=True)


class SchedulerStatus(BaseModel):
    """Schema for scheduler status response."""

    agent_id: str
    bot_id: str
    personality: str
    trade_interval: float
    review_interval: float
    started_at: Optional[str]
    last_trade_cycle: Optional[str]
    last_review: Optional[str]
    next_trade_cycle: Optional[str]
    next_review: Optional[str]
    cycles_completed: int


@router.post("/{agent_id}/scheduler/start")
async def start_agent_scheduler(
    agent_id: UUID,
    config: Optional[SchedulerConfig] = None,
    db: AsyncSession = Depends(get_db),
) -> SchedulerStatus:
    """
    Start automated trading for an agent.

    The agent will run trade cycles at the configured interval.
    """
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    if not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent must be active to start scheduler",
        )

    # Use provided config or defaults
    cfg = config or SchedulerConfig()

    try:
        await scheduler.start_agent(
            agent_id=agent_id,
            bot_id=agent.bot_id,
            personality=agent.personality,
            trade_interval_hours=cfg.trade_interval_hours,
            review_interval_hours=cfg.review_interval_hours,
            run_immediately=cfg.run_immediately,
        )

        status_info = scheduler.get_status(agent_id)

        return SchedulerStatus(
            agent_id=str(agent_id),
            bot_id=str(agent.bot_id),
            personality=agent.personality,
            trade_interval=cfg.trade_interval_hours,
            review_interval=cfg.review_interval_hours,
            started_at=status_info.get("started_at").isoformat() if status_info.get("started_at") else None,
            last_trade_cycle=None,
            last_review=None,
            next_trade_cycle=None,
            next_review=None,
            cycles_completed=0,
        )

    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/{agent_id}/scheduler/stop")
async def stop_agent_scheduler(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Stop automated trading for an agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    status_info = scheduler.get_status(agent_id)
    if not status_info:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent scheduler is not running",
        )

    await scheduler.stop_agent(agent_id)

    return {
        "agent_id": str(agent_id),
        "scheduler_stopped": True,
        "cycles_completed": status_info.get("cycles_completed", 0),
    }


@router.get("/{agent_id}/scheduler/status")
async def get_scheduler_status(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> Optional[SchedulerStatus]:
    """Get scheduler status for an agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found",
        )

    status_info = scheduler.get_status(agent_id)
    if not status_info:
        return None

    def format_dt(dt):
        if dt is None:
            return None
        if isinstance(dt, str):
            return dt
        return dt.isoformat()

    return SchedulerStatus(
        agent_id=str(agent_id),
        bot_id=str(status_info.get("bot_id")),
        personality=status_info.get("personality", "unknown"),
        trade_interval=status_info.get("trade_interval", 4.0),
        review_interval=status_info.get("review_interval", 2.0),
        started_at=format_dt(status_info.get("started_at")),
        last_trade_cycle=format_dt(status_info.get("last_trade_cycle")),
        last_review=format_dt(status_info.get("last_review")),
        next_trade_cycle=status_info.get("next_trade_cycle"),
        next_review=status_info.get("next_review"),
        cycles_completed=status_info.get("cycles_completed", 0),
    )


@router.get("/scheduler/active")
async def list_active_schedulers() -> list[dict]:
    """List all agents with active schedulers."""
    return scheduler.list_scheduled_agents()
