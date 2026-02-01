"""Celery application configuration."""

from celery import Celery
from celery.schedules import crontab

from src.config import settings

# Create Celery app
celery_app = Celery(
    "polymarket_bot",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "tasks.market_sync",
        "tasks.strategy_jobs",
        "tasks.profit_jobs",
        "tasks.snapshot_jobs",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Task execution
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    # Result backend
    result_expires=3600,  # 1 hour
    # Task routing
    task_routes={
        "tasks.market_sync.*": {"queue": "market_data"},
        "tasks.strategy_jobs.*": {"queue": "trading"},
        "tasks.profit_jobs.*": {"queue": "profit"},
        "tasks.snapshot_jobs.*": {"queue": "maintenance"},
    },
    # Beat schedule
    beat_schedule={
        # Sync market data every 5 minutes
        "sync-markets": {
            "task": "tasks.market_sync.sync_all_markets",
            "schedule": crontab(minute="*/5"),
        },
        # Update prices every minute
        "update-prices": {
            "task": "tasks.market_sync.update_prices",
            "schedule": crontab(minute="*"),
        },
        # Run strategy signals every 5 minutes
        "generate-signals": {
            "task": "tasks.strategy_jobs.generate_all_signals",
            "schedule": crontab(minute="*/5"),
        },
        # Check positions every minute
        "check-positions": {
            "task": "tasks.strategy_jobs.check_exit_conditions",
            "schedule": crontab(minute="*"),
        },
        # Create daily snapshot at midnight UTC
        "daily-snapshot": {
            "task": "tasks.snapshot_jobs.create_daily_snapshots",
            "schedule": crontab(hour=0, minute=0),
        },
        # Weekly profit calculation on Sunday at midnight
        "weekly-profit": {
            "task": "tasks.profit_jobs.calculate_weekly_profits",
            "schedule": crontab(hour=0, minute=0, day_of_week="sunday"),
        },
    },
)


@celery_app.task(bind=True)
def debug_task(self):
    """Debug task for testing Celery setup."""
    print(f"Request: {self.request!r}")
    return "OK"
