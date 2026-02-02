"""FastAPI application entrypoint."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import bot, strategies, markets, positions, analytics, health, agents
from src.config import settings
from src.db.session import init_db, close_db, get_db_session
from src.utils.logging import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Polymarket Trading Bot...")
    logger.info(f"Environment: {settings.app_env}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Configure agent gateway
    from src.agent.gateway import gateway
    from src.integrations.polymarket import PolymarketClient

    # Initialize Polymarket client (if configured)
    polymarket_client = None
    if settings.wallet_private_key:
        try:
            polymarket_client = PolymarketClient()
            await polymarket_client.initialize()
            logger.info("Polymarket client initialized")
        except Exception as e:
            logger.warning(f"Polymarket client initialization failed: {e}")

    # Configure gateway with dependencies
    gateway.configure(
        db_session_factory=get_db_session,
        polymarket_client=polymarket_client,
    )
    logger.info("Agent gateway configured")

    # Initialize scheduler
    from src.agent.scheduler import start_scheduler
    await start_scheduler()
    logger.info("Agent scheduler initialized")

    yield

    # Shutdown
    logger.info("Shutting down...")

    # Stop scheduler first (graceful shutdown)
    from src.agent.scheduler import stop_scheduler
    await stop_scheduler()
    logger.info("Agent scheduler stopped")

    # Shutdown gateway
    await gateway.shutdown()
    logger.info("Agent gateway shutdown")

    await close_db()
    logger.info("Database connections closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Polymarket Trading Bot",
        description="AI-powered trading bot for Polymarket prediction markets",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(health.router, tags=["Health"])
    app.include_router(bot.router, prefix="/api/v1/bots", tags=["Bots"])
    app.include_router(strategies.router, prefix="/api/v1/strategies", tags=["Strategies"])
    app.include_router(markets.router, prefix="/api/v1/markets", tags=["Markets"])
    app.include_router(positions.router, prefix="/api/v1/positions", tags=["Positions"])
    app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
    app.include_router(agents.router, prefix="/api/v1/agents", tags=["Agents"])

    return app


# Create app instance
app = create_app()


@app.get("/")
async def root() -> dict:
    """Root endpoint."""
    return {
        "name": "Polymarket Trading Bot",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs" if settings.debug else None,
    }
