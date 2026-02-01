# Polymarket AI Trading Bot System - Technical Specification

## Overview

A modular, AI-powered trading system for Polymarket prediction markets with strategy backtesting, live deployment, risk management, and automated profit extraction.

---

## Table of Contents

1. [Features](#1-features)
2. [Architecture](#2-architecture)
3. [Tech Stack](#3-tech-stack)
4. [Database Schema](#4-database-schema)
5. [Project Structure](#5-project-structure)
6. [Key Implementation Details](#6-key-implementation-details)
7. [Configuration](#7-configuration)
8. [Deployment Strategy](#8-deployment-strategy)
9. [Cost Estimates](#9-cost-estimates)
10. [Risk Warnings](#10-risk-warnings)

---

## 1. Features

### Core Trading Features

- **Multi-Strategy Portfolio**: Run 3-10 strategies simultaneously with configurable allocation
- **Wallet Integration**: Connect via private key or WalletConnect for Polygon transactions
- **Order Management**: Limit/market orders via Polymarket CLOB API
- **Position Tracking**: Real-time P&L, exposure, and margin monitoring

### Strategy Engine

- **Backtesting**: Historical simulation with realistic slippage/fees
- **Paper Trading**: Live market data, simulated execution
- **Live Trading**: Automated order execution with safety limits
- **Strategy Types**: Arbitrage, momentum, mean-reversion, sentiment-based, ML predictions

### AI/ML Components

- **Strategy Optimizer**: Hyperparameter tuning via Bayesian optimization
- **Market Predictor**: Probability estimation models (news, sentiment, historical patterns)
- **Risk Assessor**: Dynamic position sizing based on Kelly criterion + volatility
- **Meta-Learner**: Learns which strategies work in which market conditions

### Risk Management

- **Max Drawdown Limit**: Auto-pause at configurable threshold (e.g., 20%)
- **Position Limits**: Max exposure per market and total
- **Correlation Monitor**: Prevent over-concentration in correlated outcomes
- **Circuit Breaker**: Halt trading on anomalies or API issues

### Profit Management

- **Weekly Settlement**: Automated profit calculation and withdrawal
- **Compound Mode**: Reinvest profits to grow bankroll
- **Reserve Buffer**: Maintain minimum balance for active positions

### Monitoring & Alerts

- **Dashboard**: Real-time portfolio view, strategy performance
- **Notifications**: Telegram/Discord alerts for trades, errors, profit milestones
- **Audit Log**: Complete trade history with reasoning

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │  Web UI     │  │  CLI        │  │  Telegram   │  │  REST API           │ │
│  │  (React)    │  │  (Python)   │  │  Bot        │  │  (FastAPI)          │ │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘ │
└─────────┼────────────────┼────────────────┼────────────────────┼────────────┘
          │                │                │                    │
          └────────────────┴────────────────┴────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CORE SERVICES                                      │
│                                                                              │
│  ┌────────────────────┐    ┌────────────────────┐    ┌──────────────────┐   │
│  │  ORCHESTRATOR      │    │  STRATEGY ENGINE   │    │  RISK MANAGER    │   │
│  │  ─────────────     │    │  ────────────────  │    │  ────────────    │   │
│  │  - Job Scheduler   │◄──►│  - Backtester      │◄──►│  - Position      │   │
│  │  - State Machine   │    │  - Paper Trader    │    │    Sizing        │   │
│  │  - Event Router    │    │  - Live Trader     │    │  - Drawdown      │   │
│  │  - Error Handler   │    │  - Signal Gen      │    │  - Correlation   │   │
│  └────────────────────┘    └────────────────────┘    └──────────────────┘   │
│            │                        │                        │              │
│            ▼                        ▼                        ▼              │
│  ┌────────────────────┐    ┌────────────────────┐    ┌──────────────────┐   │
│  │  AI/ML ENGINE      │    │  DATA PIPELINE     │    │  WALLET MANAGER  │   │
│  │  ─────────────     │    │  ─────────────     │    │  ──────────────  │   │
│  │  - LLM Agent       │    │  - Market Feed     │    │  - Key Vault     │   │
│  │  - Predictor       │    │  - News Ingest     │    │  - Tx Builder    │   │
│  │  - Optimizer       │    │  - Social Feed     │    │  - Gas Manager   │   │
│  │  - Meta-Learner    │    │  - Normalizer      │    │  - Nonce Tracker │   │
│  └────────────────────┘    └────────────────────┘    └──────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          EXTERNAL INTEGRATIONS                               │
│                                                                              │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐  ┌───────────┐  │
│  │  Polymarket    │  │  Polygon RPC   │  │  News APIs     │  │  LLM API  │  │
│  │  CLOB API      │  │  (Alchemy)     │  │  (NewsAPI,     │  │  (Claude/ │  │
│  │                │  │                │  │   Twitter)     │  │   OpenAI) │  │
│  └────────────────┘  └────────────────┘  └────────────────┘  └───────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA LAYER                                      │
│                                                                              │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐ │
│  │  PostgreSQL        │  │  Redis             │  │  TimescaleDB           │ │
│  │  ──────────────    │  │  ─────             │  │  ───────────           │ │
│  │  - Users/Config    │  │  - Session Cache   │  │  - Price History       │ │
│  │  - Strategies      │  │  - Rate Limits     │  │  - Trade Ticks         │ │
│  │  - Trades          │  │  - Live Positions  │  │  - Performance Metrics │ │
│  │  - Audit Logs      │  │  - Market State    │  │  - Market Snapshots    │ │
│  └────────────────────┘  └────────────────────┘  └────────────────────────┘ │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Market Data Ingestion**: Polymarket API → Data Pipeline → TimescaleDB/Redis
2. **Signal Generation**: Market Data + AI Analysis → Strategy Engine → Signals
3. **Risk Validation**: Signals → Risk Manager → Approved Orders
4. **Execution**: Approved Orders → Wallet Manager → Polymarket CLOB
5. **Monitoring**: All components → Prometheus/Grafana → Alerts

---

## 3. Tech Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Language** | Python 3.11+ | ML ecosystem, async support, web3 libs |
| **Web Framework** | FastAPI | Async, typed, OpenAPI docs |
| **Task Queue** | Celery + Redis | Distributed task scheduling |
| **Scheduler** | APScheduler | Cron-like job scheduling |
| **Database** | PostgreSQL 15 | ACID, JSONB for flexible schemas |
| **Time-Series DB** | TimescaleDB | Efficient market data storage |
| **Cache** | Redis | Real-time state, pub/sub |
| **Web3** | web3.py + py_clob_client | Polymarket integration |
| **ML Framework** | scikit-learn, XGBoost | Strategy models |
| **LLM** | Anthropic Claude API | News analysis, market reasoning |
| **Optimization** | Optuna | Hyperparameter tuning |
| **Frontend** | React + Vite + TailwindCSS | Dashboard (optional) |
| **Monitoring** | Prometheus + Grafana | Metrics and alerting |
| **Logging** | structlog + Loki | Structured logs |
| **Notifications** | python-telegram-bot | Alerts |
| **Containerization** | Docker + Docker Compose | Local dev and deployment |
| **Deployment** | Railway / Fly.io / VPS | Low-cost hosting |
| **Secrets** | AWS KMS / HashiCorp Vault | Wallet key encryption |

### Python Dependencies

```txt
# Core
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.5.0
pydantic-settings>=2.1.0

# Database
sqlalchemy>=2.0.0
asyncpg>=0.29.0
alembic>=1.12.0
redis>=5.0.0

# Task Queue
celery>=5.3.0
apscheduler>=3.10.0

# Web3/Blockchain
web3>=6.11.0
py-clob-client>=0.1.0
eth-account>=0.10.0

# AI/ML
anthropic>=0.7.0
scikit-learn>=1.3.0
xgboost>=2.0.0
optuna>=3.4.0
numpy>=1.26.0
pandas>=2.1.0

# Data
httpx>=0.25.0
websockets>=12.0
aiohttp>=3.9.0

# Monitoring
prometheus-client>=0.19.0
structlog>=23.2.0

# Notifications
python-telegram-bot>=20.6

# Testing
pytest>=7.4.0
pytest-asyncio>=0.21.0
pytest-cov>=4.1.0

# Utils
python-dotenv>=1.0.0
cryptography>=41.0.0
```

---

## 4. Database Schema

### PostgreSQL Tables

```sql
-- ============================================================================
-- USERS AND CONFIGURATION
-- ============================================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wallet_address VARCHAR(42) UNIQUE NOT NULL,
    encrypted_private_key TEXT, -- AES-256 encrypted
    created_at TIMESTAMPTZ DEFAULT NOW(),
    settings JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE bot_config (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    name VARCHAR(100) NOT NULL,
    initial_capital DECIMAL(20, 6) NOT NULL,
    current_capital DECIMAL(20, 6) NOT NULL,
    max_drawdown_pct DECIMAL(5, 2) DEFAULT 20.00,
    profit_withdrawal_pct DECIMAL(5, 2) DEFAULT 50.00,
    withdrawal_frequency VARCHAR(20) DEFAULT 'weekly',
    is_active BOOLEAN DEFAULT false,
    mode VARCHAR(20) DEFAULT 'paper', -- paper, live
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- STRATEGY MANAGEMENT
-- ============================================================================

CREATE TABLE strategies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL, -- momentum, arbitrage, sentiment, ml_predictor
    parameters JSONB NOT NULL,
    allocation_pct DECIMAL(5, 2) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    performance_score DECIMAL(10, 4) DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE strategy_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_id UUID REFERENCES strategies(id),
    version INT NOT NULL,
    parameters JSONB NOT NULL,
    backtest_sharpe DECIMAL(10, 4),
    backtest_return DECIMAL(10, 4),
    backtest_max_dd DECIMAL(10, 4),
    promoted_to_live BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- MARKETS AND POSITIONS
-- ============================================================================

CREATE TABLE markets (
    id VARCHAR(100) PRIMARY KEY, -- Polymarket condition_id
    question TEXT NOT NULL,
    end_date TIMESTAMPTZ,
    category VARCHAR(50),
    tags TEXT[],
    volume_24h DECIMAL(20, 6),
    liquidity DECIMAL(20, 6),
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE market_outcomes (
    id VARCHAR(100) PRIMARY KEY, -- Polymarket token_id
    market_id VARCHAR(100) REFERENCES markets(id),
    name VARCHAR(200) NOT NULL,
    current_price DECIMAL(10, 6),
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE positions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    strategy_id UUID REFERENCES strategies(id),
    market_id VARCHAR(100) REFERENCES markets(id),
    outcome_id VARCHAR(100) REFERENCES market_outcomes(id),
    side VARCHAR(10) NOT NULL, -- buy, sell
    quantity DECIMAL(20, 6) NOT NULL,
    avg_entry_price DECIMAL(10, 6) NOT NULL,
    current_price DECIMAL(10, 6),
    unrealized_pnl DECIMAL(20, 6),
    status VARCHAR(20) DEFAULT 'open', -- open, closed, liquidated
    opened_at TIMESTAMPTZ DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    close_reason VARCHAR(50) -- profit_target, stop_loss, market_resolved, manual
);

-- ============================================================================
-- ORDER MANAGEMENT
-- ============================================================================

CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    strategy_id UUID REFERENCES strategies(id),
    position_id UUID REFERENCES positions(id),
    market_id VARCHAR(100) REFERENCES markets(id),
    outcome_id VARCHAR(100) REFERENCES market_outcomes(id),
    polymarket_order_id VARCHAR(100),
    type VARCHAR(20) NOT NULL, -- market, limit
    side VARCHAR(10) NOT NULL, -- buy, sell
    quantity DECIMAL(20, 6) NOT NULL,
    price DECIMAL(10, 6), -- for limit orders
    filled_quantity DECIMAL(20, 6) DEFAULT 0,
    avg_fill_price DECIMAL(10, 6),
    status VARCHAR(20) DEFAULT 'pending', -- pending, open, filled, partial, cancelled, failed
    tx_hash VARCHAR(66),
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- SIGNALS AND DECISIONS
-- ============================================================================

CREATE TABLE signals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_id UUID REFERENCES strategies(id),
    market_id VARCHAR(100) REFERENCES markets(id),
    outcome_id VARCHAR(100) REFERENCES market_outcomes(id),
    signal_type VARCHAR(20) NOT NULL, -- entry, exit, adjust
    direction VARCHAR(10), -- long, short
    strength DECIMAL(5, 4), -- 0-1
    predicted_prob DECIMAL(5, 4),
    confidence DECIMAL(5, 4),
    reasoning JSONB,
    executed BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- PERFORMANCE TRACKING
-- ============================================================================

CREATE TABLE daily_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    snapshot_date DATE NOT NULL,
    starting_capital DECIMAL(20, 6),
    ending_capital DECIMAL(20, 6),
    total_pnl DECIMAL(20, 6),
    realized_pnl DECIMAL(20, 6),
    unrealized_pnl DECIMAL(20, 6),
    num_trades INT,
    win_rate DECIMAL(5, 4),
    sharpe_ratio DECIMAL(10, 4),
    max_drawdown DECIMAL(10, 4),
    positions_snapshot JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(bot_id, snapshot_date)
);

CREATE TABLE withdrawals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    amount DECIMAL(20, 6) NOT NULL,
    tx_hash VARCHAR(66),
    status VARCHAR(20) DEFAULT 'pending',
    withdrawal_type VARCHAR(20), -- profit, full
    period_start DATE,
    period_end DATE,
    gross_profit DECIMAL(20, 6),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- AI/ML MODELS
-- ============================================================================

CREATE TABLE ml_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_id UUID REFERENCES strategies(id),
    model_type VARCHAR(50) NOT NULL,
    version INT NOT NULL,
    parameters JSONB,
    training_metrics JSONB,
    model_path TEXT, -- S3 or local path
    is_active BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- AUDIT AND LOGGING
-- ============================================================================

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bot_id UUID REFERENCES bot_config(id),
    event_type VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50),
    entity_id UUID,
    old_value JSONB,
    new_value JSONB,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INDEXES
-- ============================================================================

CREATE INDEX idx_positions_bot_status ON positions(bot_id, status);
CREATE INDEX idx_orders_bot_status ON orders(bot_id, status);
CREATE INDEX idx_signals_strategy_created ON signals(strategy_id, created_at DESC);
CREATE INDEX idx_daily_snapshots_bot_date ON daily_snapshots(bot_id, snapshot_date DESC);
CREATE INDEX idx_audit_log_bot_created ON audit_log(bot_id, created_at DESC);
CREATE INDEX idx_markets_category ON markets(category);
CREATE INDEX idx_markets_end_date ON markets(end_date);
CREATE INDEX idx_market_outcomes_market ON market_outcomes(market_id);
```

### TimescaleDB Hypertables

```sql
-- ============================================================================
-- PRICE HISTORY (TIME-SERIES)
-- ============================================================================

CREATE TABLE price_ticks (
    time TIMESTAMPTZ NOT NULL,
    outcome_id VARCHAR(100) NOT NULL,
    bid_price DECIMAL(10, 6),
    ask_price DECIMAL(10, 6),
    mid_price DECIMAL(10, 6),
    volume DECIMAL(20, 6)
);

SELECT create_hypertable('price_ticks', 'time');

CREATE INDEX idx_price_ticks_outcome ON price_ticks(outcome_id, time DESC);

-- Continuous aggregate for OHLCV (1 hour)
CREATE MATERIALIZED VIEW price_ohlcv_1h
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', time) AS bucket,
    outcome_id,
    first(mid_price, time) AS open,
    max(mid_price) AS high,
    min(mid_price) AS low,
    last(mid_price, time) AS close,
    sum(volume) AS volume
FROM price_ticks
GROUP BY bucket, outcome_id;

-- Continuous aggregate for OHLCV (1 day)
CREATE MATERIALIZED VIEW price_ohlcv_1d
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 day', time) AS bucket,
    outcome_id,
    first(mid_price, time) AS open,
    max(mid_price) AS high,
    min(mid_price) AS low,
    last(mid_price, time) AS close,
    sum(volume) AS volume
FROM price_ticks
GROUP BY bucket, outcome_id;

-- ============================================================================
-- STRATEGY PERFORMANCE METRICS
-- ============================================================================

CREATE TABLE strategy_metrics (
    time TIMESTAMPTZ NOT NULL,
    strategy_id UUID NOT NULL,
    metric_name VARCHAR(50) NOT NULL,
    metric_value DECIMAL(20, 6)
);

SELECT create_hypertable('strategy_metrics', 'time');

CREATE INDEX idx_strategy_metrics_strategy ON strategy_metrics(strategy_id, time DESC);

-- ============================================================================
-- RETENTION POLICIES
-- ============================================================================

-- Keep raw ticks for 30 days
SELECT add_retention_policy('price_ticks', INTERVAL '30 days');

-- Keep hourly aggregates for 1 year
SELECT add_retention_policy('price_ohlcv_1h', INTERVAL '365 days');

-- Keep daily aggregates indefinitely (no policy)
```

### Redis Keys Structure

```
# ============================================================================
# LIVE STATE
# ============================================================================

bot:{bot_id}:state                    -> JSON { status, capital, last_update }
bot:{bot_id}:positions                -> Hash { position_id -> position JSON }
bot:{bot_id}:pending_orders           -> Set of order_ids
bot:{bot_id}:active_strategies        -> Set of strategy_ids

# ============================================================================
# MARKET DATA CACHE
# ============================================================================

market:{market_id}:info               -> JSON { question, end_date, category }
market:{market_id}:orderbook          -> JSON { bids, asks, timestamp }
market:{market_id}:price:{outcome_id} -> DECIMAL (current price)
markets:active                        -> Set of active market_ids

# ============================================================================
# RATE LIMITING
# ============================================================================

ratelimit:polymarket:orders           -> Counter with 60s TTL (max 10/min)
ratelimit:polymarket:queries          -> Counter with 1s TTL (max 5/sec)
ratelimit:llm:requests                -> Counter with 60s TTL (max 20/min)
ratelimit:llm:tokens                  -> Counter with 60s TTL (max 100k/min)

# ============================================================================
# PUB/SUB CHANNELS
# ============================================================================

channel:signals                       -> Strategy signals (JSON)
channel:trades                        -> Trade executions (JSON)
channel:alerts                        -> System alerts (JSON)
channel:price_updates                 -> Price changes (JSON)

# ============================================================================
# SESSION/LOCK MANAGEMENT
# ============================================================================

lock:bot:{bot_id}                     -> String with TTL (distributed lock)
lock:strategy:{strategy_id}           -> String with TTL
lock:order:{order_id}                 -> String with TTL
session:user:{user_id}                -> JSON { token, expires_at }
```

---

## 5. Project Structure

```
polymarket-bot/
├── docker-compose.yml
├── docker-compose.prod.yml
├── Dockerfile
├── Dockerfile.worker
├── pyproject.toml
├── poetry.lock
├── alembic.ini
├── .env.example
├── .gitignore
├── README.md
├── Makefile
│
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial_schema.py
│
├── src/
│   ├── __init__.py
│   ├── main.py                        # FastAPI app entrypoint
│   ├── config.py                      # Settings management (pydantic-settings)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── bot.py                 # Bot CRUD, start/stop/pause
│   │   │   ├── strategies.py          # Strategy management
│   │   │   ├── markets.py             # Market data endpoints
│   │   │   ├── positions.py           # Position tracking
│   │   │   ├── orders.py              # Order management
│   │   │   ├── analytics.py           # Performance metrics
│   │   │   ├── backtest.py            # Backtesting endpoints
│   │   │   └── webhooks.py            # External webhooks
│   │   ├── deps.py                    # Dependency injection
│   │   ├── middleware.py              # Auth, logging, rate limiting
│   │   └── schemas.py                 # Pydantic request/response models
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── orchestrator.py            # Main bot coordinator
│   │   ├── scheduler.py               # Job scheduling (APScheduler)
│   │   ├── state_machine.py           # Bot state management
│   │   ├── event_bus.py               # Internal event routing
│   │   └── exceptions.py              # Custom exceptions
│   │
│   ├── strategies/
│   │   ├── __init__.py
│   │   ├── base.py                    # Abstract strategy class
│   │   ├── registry.py                # Strategy registration
│   │   ├── momentum.py                # Price momentum strategy
│   │   ├── mean_reversion.py          # Mean reversion strategy
│   │   ├── arbitrage.py               # Cross-market arbitrage
│   │   ├── sentiment.py               # News/social sentiment
│   │   ├── ml_predictor.py            # ML-based predictions
│   │   ├── value.py                   # Value betting (Kelly)
│   │   └── meta_strategy.py           # Strategy selector/allocator
│   │
│   ├── trading/
│   │   ├── __init__.py
│   │   ├── engine.py                  # Trade execution engine
│   │   ├── backtester.py              # Historical backtesting
│   │   ├── paper_trader.py            # Paper trading mode
│   │   ├── order_manager.py           # Order lifecycle management
│   │   ├── position_manager.py        # Position tracking & updates
│   │   └── execution.py               # Order execution logic
│   │
│   ├── risk/
│   │   ├── __init__.py
│   │   ├── manager.py                 # Risk management coordinator
│   │   ├── position_sizer.py          # Kelly criterion, fixed fractional
│   │   ├── drawdown.py                # Drawdown monitoring
│   │   ├── correlation.py             # Correlation analysis
│   │   ├── circuit_breaker.py         # Emergency stop logic
│   │   └── limits.py                  # Risk limit definitions
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── llm_agent.py               # Claude API integration
│   │   ├── predictor.py               # Probability prediction models
│   │   ├── optimizer.py               # Optuna hyperparameter tuning
│   │   ├── meta_learner.py            # Strategy selection ML
│   │   ├── embeddings.py              # Text embeddings for similarity
│   │   └── prompts/
│   │       ├── __init__.py
│   │       ├── market_analysis.py     # Market analysis prompts
│   │       ├── news_analysis.py       # News interpretation prompts
│   │       ├── trade_reasoning.py     # Trade decision prompts
│   │       └── risk_assessment.py     # Risk evaluation prompts
│   │
│   ├── data/
│   │   ├── __init__.py
│   │   ├── market_feed.py             # Polymarket data streaming
│   │   ├── news_ingest.py             # News API integration
│   │   ├── social_feed.py             # Twitter/social data
│   │   ├── normalizer.py              # Data normalization
│   │   ├── cache.py                   # Redis cache layer
│   │   └── historical.py              # Historical data fetching
│   │
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── polymarket/
│   │   │   ├── __init__.py
│   │   │   ├── client.py              # CLOB API wrapper
│   │   │   ├── orders.py              # Order operations
│   │   │   ├── markets.py             # Market queries
│   │   │   ├── positions.py           # Position queries
│   │   │   ├── websocket.py           # Real-time WebSocket feed
│   │   │   └── types.py               # Polymarket-specific types
│   │   ├── polygon/
│   │   │   ├── __init__.py
│   │   │   ├── rpc.py                 # Blockchain RPC client
│   │   │   └── contracts.py           # Smart contract interactions
│   │   ├── news/
│   │   │   ├── __init__.py
│   │   │   ├── newsapi.py             # NewsAPI integration
│   │   │   └── aggregator.py          # Multi-source aggregation
│   │   └── notifications/
│   │       ├── __init__.py
│   │       ├── telegram.py            # Telegram bot
│   │       ├── discord.py             # Discord webhooks
│   │       └── base.py                # Notification interface
│   │
│   ├── wallet/
│   │   ├── __init__.py
│   │   ├── manager.py                 # Wallet operations coordinator
│   │   ├── vault.py                   # Key encryption/decryption
│   │   ├── gas.py                     # Gas estimation and management
│   │   ├── nonce.py                   # Nonce tracking
│   │   └── transactions.py            # Transaction building/signing
│   │
│   ├── profit/
│   │   ├── __init__.py
│   │   ├── tracker.py                 # P&L calculation
│   │   ├── withdrawal.py              # Profit withdrawal logic
│   │   ├── compound.py                # Reinvestment logic
│   │   └── reports.py                 # Performance reports
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── session.py                 # SQLAlchemy async session
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── bot.py
│   │   │   ├── strategy.py
│   │   │   ├── market.py
│   │   │   ├── position.py
│   │   │   ├── order.py
│   │   │   └── audit.py
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── base.py                # Base repository class
│   │       ├── bot.py
│   │       ├── strategy.py
│   │       ├── position.py
│   │       ├── order.py
│   │       └── market.py
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logging.py                 # Structured logging setup
│       ├── metrics.py                 # Prometheus metrics
│       ├── decorators.py              # Utility decorators
│       ├── validators.py              # Input validation
│       └── helpers.py                 # Misc helper functions
│
├── tasks/
│   ├── __init__.py
│   ├── celery_app.py                  # Celery configuration
│   ├── market_sync.py                 # Market data synchronization
│   ├── strategy_jobs.py               # Strategy execution tasks
│   ├── profit_jobs.py                 # Weekly profit calculation
│   ├── snapshot_jobs.py               # Daily snapshot creation
│   └── maintenance.py                 # Cleanup, optimization tasks
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                    # Pytest fixtures
│   ├── factories.py                   # Test data factories
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_strategies.py
│   │   ├── test_risk.py
│   │   ├── test_position_sizer.py
│   │   └── test_profit.py
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── test_polymarket_client.py
│   │   ├── test_order_flow.py
│   │   └── test_backtester.py
│   └── e2e/
│       ├── __init__.py
│       └── test_full_cycle.py
│
├── scripts/
│   ├── init_db.py                     # Database initialization
│   ├── backfill_data.py               # Historical data backfill
│   ├── run_backtest.py                # CLI backtest runner
│   ├── export_trades.py               # Trade history export
│   └── health_check.py                # System health check
│
├── notebooks/
│   ├── strategy_analysis.ipynb        # Strategy performance analysis
│   ├── market_exploration.ipynb       # Market data exploration
│   └── ml_training.ipynb              # ML model training
│
└── frontend/                          # Optional React dashboard
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── tsconfig.json
    ├── index.html
    ├── public/
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api/
        │   └── client.ts
        ├── components/
        │   ├── Dashboard.tsx
        │   ├── PositionCard.tsx
        │   ├── StrategyList.tsx
        │   ├── PerformanceChart.tsx
        │   └── AlertPanel.tsx
        ├── pages/
        │   ├── Home.tsx
        │   ├── Strategies.tsx
        │   ├── Markets.tsx
        │   ├── Analytics.tsx
        │   └── Settings.tsx
        ├── hooks/
        │   ├── useWebSocket.ts
        │   └── useBot.ts
        └── styles/
            └── globals.css
```

---

## 6. Key Implementation Details

### 6.1 Strategy Base Class

```python
# src/strategies/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

@dataclass
class Signal:
    """Trading signal generated by a strategy."""
    strategy_id: uuid.UUID
    market_id: str
    outcome_id: str
    signal_type: str  # entry, exit, adjust
    direction: str  # long, short
    strength: Decimal  # 0-1, signal strength
    predicted_prob: Decimal  # predicted probability
    confidence: Decimal  # model confidence
    reasoning: Dict[str, Any]  # explanation for audit
    suggested_size: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StrategyContext:
    """Context passed to strategy for decision making."""
    current_capital: Decimal
    current_positions: List[Dict]
    market_data: Dict[str, Any]
    historical_data: Dict[str, Any]
    news_data: List[Dict]
    timestamp: datetime


class BaseStrategy(ABC):
    """Abstract base class for all trading strategies."""

    def __init__(
        self,
        strategy_id: uuid.UUID,
        parameters: Dict[str, Any],
        allocation_pct: Decimal
    ):
        self.strategy_id = strategy_id
        self.parameters = parameters
        self.allocation_pct = allocation_pct
        self.positions: Dict[str, Any] = {}
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize strategy (load models, warm up caches, etc.)."""
        self._initialized = True

    @property
    @abstractmethod
    def name(self) -> str:
        """Strategy name for display."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Strategy description."""
        pass

    @abstractmethod
    async def generate_signals(
        self,
        context: StrategyContext
    ) -> List[Signal]:
        """
        Generate trading signals based on current context.

        Args:
            context: Current market context and portfolio state

        Returns:
            List of trading signals
        """
        pass

    @abstractmethod
    async def should_exit(
        self,
        position: Dict[str, Any],
        context: StrategyContext
    ) -> tuple[bool, str, Optional[Decimal]]:
        """
        Determine if a position should be closed.

        Args:
            position: Current position data
            context: Current market context

        Returns:
            Tuple of (should_exit, reason, suggested_price)
        """
        pass

    @abstractmethod
    def get_required_data(self) -> List[str]:
        """
        Return list of data feeds this strategy needs.

        Options: price_feed, orderbook, news, social, historical_1h,
                 historical_1d, market_metadata
        """
        pass

    def get_default_parameters(self) -> Dict[str, Any]:
        """Return default parameter values for this strategy."""
        return {}

    def validate_parameters(self, params: Dict[str, Any]) -> tuple[bool, str]:
        """Validate strategy parameters."""
        return True, "OK"

    async def on_fill(
        self,
        order: Dict[str, Any],
        position: Dict[str, Any]
    ) -> None:
        """Called when an order is filled. Override for custom logic."""
        pass

    async def on_market_resolved(
        self,
        market_id: str,
        winning_outcome: str,
        position: Optional[Dict[str, Any]]
    ) -> None:
        """Called when a market resolves. Override for learning."""
        pass

    async def on_error(self, error: Exception, context: str) -> None:
        """Called when an error occurs. Override for custom handling."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        """Serialize strategy state for persistence."""
        return {
            "strategy_id": str(self.strategy_id),
            "name": self.name,
            "parameters": self.parameters,
            "allocation_pct": str(self.allocation_pct),
            "positions": self.positions,
        }
```

### 6.2 Momentum Strategy Example

```python
# src/strategies/momentum.py
from decimal import Decimal
from typing import List, Dict, Any
import numpy as np

from .base import BaseStrategy, Signal, StrategyContext


class MomentumStrategy(BaseStrategy):
    """
    Price momentum strategy that identifies trending markets.

    Buys outcomes with positive price momentum and sells when momentum reverses.
    Uses moving average crossovers and rate of change indicators.
    """

    @property
    def name(self) -> str:
        return "Momentum"

    @property
    def description(self) -> str:
        return "Trend-following strategy using price momentum indicators"

    def get_required_data(self) -> List[str]:
        return ["price_feed", "historical_1h", "orderbook"]

    def get_default_parameters(self) -> Dict[str, Any]:
        return {
            "fast_ma_period": 6,      # Fast moving average (hours)
            "slow_ma_period": 24,     # Slow moving average (hours)
            "roc_period": 12,         # Rate of change period
            "min_momentum": 0.02,     # Minimum momentum threshold
            "exit_momentum": -0.01,   # Exit when momentum drops below
            "min_volume": 1000,       # Minimum 24h volume
            "min_liquidity": 500,     # Minimum orderbook liquidity
        }

    async def generate_signals(
        self,
        context: StrategyContext
    ) -> List[Signal]:
        signals = []

        for market_id, market_data in context.market_data.items():
            for outcome in market_data.get("outcomes", []):
                signal = await self._analyze_outcome(
                    market_id,
                    outcome,
                    context
                )
                if signal:
                    signals.append(signal)

        return signals

    async def _analyze_outcome(
        self,
        market_id: str,
        outcome: Dict,
        context: StrategyContext
    ) -> Optional[Signal]:
        outcome_id = outcome["id"]
        current_price = Decimal(str(outcome["price"]))

        # Get historical prices
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        if len(historical) < self.parameters["slow_ma_period"]:
            return None  # Not enough data

        prices = np.array([float(h["close"]) for h in historical])

        # Calculate indicators
        fast_ma = np.mean(prices[-self.parameters["fast_ma_period"]:])
        slow_ma = np.mean(prices[-self.parameters["slow_ma_period"]:])

        roc_period = self.parameters["roc_period"]
        roc = (prices[-1] - prices[-roc_period]) / prices[-roc_period]

        # Momentum signal
        momentum = (fast_ma - slow_ma) / slow_ma

        # Check if we already have a position
        position_key = f"{market_id}:{outcome_id}"
        has_position = position_key in self.positions

        # Generate entry signal
        if not has_position and momentum > self.parameters["min_momentum"]:
            # Validate volume and liquidity
            if outcome.get("volume_24h", 0) < self.parameters["min_volume"]:
                return None

            # Calculate signal strength (0-1)
            strength = min(1.0, momentum / 0.10)  # Cap at 10% momentum

            # Confidence based on consistency
            confidence = self._calculate_confidence(prices, momentum)

            return Signal(
                strategy_id=self.strategy_id,
                market_id=market_id,
                outcome_id=outcome_id,
                signal_type="entry",
                direction="long",
                strength=Decimal(str(round(strength, 4))),
                predicted_prob=Decimal(str(round(float(current_price) + momentum * 0.5, 4))),
                confidence=Decimal(str(round(confidence, 4))),
                reasoning={
                    "momentum": round(momentum, 4),
                    "roc": round(roc, 4),
                    "fast_ma": round(fast_ma, 4),
                    "slow_ma": round(slow_ma, 4),
                    "trigger": "momentum_crossover"
                },
                metadata={"strategy_type": "momentum"}
            )

        return None

    def _calculate_confidence(
        self,
        prices: np.ndarray,
        momentum: float
    ) -> float:
        """Calculate confidence based on price consistency."""
        # Higher confidence if momentum has been consistent
        returns = np.diff(prices) / prices[:-1]
        positive_returns = np.sum(returns[-12:] > 0) / 12

        # Volatility penalty
        volatility = np.std(returns[-24:])
        vol_penalty = min(1.0, volatility * 10)

        confidence = positive_returns * (1 - vol_penalty * 0.3)
        return max(0.1, min(0.95, confidence))

    async def should_exit(
        self,
        position: Dict[str, Any],
        context: StrategyContext
    ) -> tuple[bool, str, Optional[Decimal]]:
        market_id = position["market_id"]
        outcome_id = position["outcome_id"]
        entry_price = Decimal(str(position["avg_entry_price"]))

        # Get current data
        market_data = context.market_data.get(market_id, {})
        outcome = next(
            (o for o in market_data.get("outcomes", [])
             if o["id"] == outcome_id),
            None
        )

        if not outcome:
            return True, "outcome_not_found", None

        current_price = Decimal(str(outcome["price"]))

        # Get historical for momentum calculation
        history_key = f"{market_id}:{outcome_id}"
        historical = context.historical_data.get(history_key, [])

        if len(historical) < self.parameters["slow_ma_period"]:
            return False, "", None

        prices = np.array([float(h["close"]) for h in historical])
        fast_ma = np.mean(prices[-self.parameters["fast_ma_period"]:])
        slow_ma = np.mean(prices[-self.parameters["slow_ma_period"]:])
        momentum = (fast_ma - slow_ma) / slow_ma

        # Exit conditions
        pnl_pct = (current_price - entry_price) / entry_price

        # Stop loss: -15%
        if pnl_pct < Decimal("-0.15"):
            return True, "stop_loss", current_price

        # Momentum reversal
        if momentum < self.parameters["exit_momentum"]:
            return True, "momentum_reversal", current_price

        # Take profit at +30%
        if pnl_pct > Decimal("0.30"):
            return True, "take_profit", current_price

        return False, "", None
```

### 6.3 Polymarket Client

```python
# src/integrations/polymarket/client.py
from typing import Optional, List, Dict, Any
from decimal import Decimal
import asyncio
import logging

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import OrderArgs, OrderType, ApiCreds
from py_clob_client.order_builder.constants import BUY, SELL

from src.config import settings

logger = logging.getLogger(__name__)


class PolymarketClient:
    """
    Async wrapper for Polymarket CLOB API.

    Handles authentication, order placement, and market data queries.
    """

    def __init__(self, private_key: str):
        self.host = settings.POLYMARKET_API_HOST
        self.chain_id = settings.POLYGON_CHAIN_ID
        self._private_key = private_key
        self._client: Optional[ClobClient] = None
        self._api_creds: Optional[ApiCreds] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize client and derive API credentials."""
        if self._initialized:
            return

        # Run sync initialization in executor
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._sync_init)
        self._initialized = True
        logger.info("Polymarket client initialized")

    def _sync_init(self) -> None:
        """Synchronous initialization."""
        self._client = ClobClient(
            self.host,
            key=self._private_key,
            chain_id=self.chain_id,
        )
        self._api_creds = self._client.derive_api_key()
        self._client.set_api_creds(self._api_creds)

    async def get_markets(
        self,
        next_cursor: Optional[str] = None,
        active_only: bool = True
    ) -> Dict[str, Any]:
        """
        Fetch available markets.

        Args:
            next_cursor: Pagination cursor
            active_only: Only return active markets

        Returns:
            Dict with markets list and next cursor
        """
        await self.initialize()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._client.get_markets(next_cursor=next_cursor)
        )

        if active_only:
            result["data"] = [
                m for m in result.get("data", [])
                if m.get("active", False)
            ]

        return result

    async def get_market(self, condition_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific market by condition ID."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.get_market(condition_id)
        )

    async def get_orderbook(
        self,
        token_id: str
    ) -> Dict[str, Any]:
        """
        Get current orderbook for an outcome token.

        Args:
            token_id: The outcome token ID

        Returns:
            Orderbook with bids and asks
        """
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.get_order_book(token_id)
        )

    async def get_price(self, token_id: str) -> Dict[str, Any]:
        """Get current mid price for a token."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.get_price(token_id)
        )

    async def get_spread(self, token_id: str) -> Dict[str, Decimal]:
        """Get bid-ask spread for a token."""
        orderbook = await self.get_orderbook(token_id)

        best_bid = Decimal("0")
        best_ask = Decimal("1")

        if orderbook.get("bids"):
            best_bid = Decimal(str(orderbook["bids"][0]["price"]))
        if orderbook.get("asks"):
            best_ask = Decimal(str(orderbook["asks"][0]["price"]))

        return {
            "bid": best_bid,
            "ask": best_ask,
            "spread": best_ask - best_bid,
            "mid": (best_bid + best_ask) / 2
        }

    async def place_limit_order(
        self,
        token_id: str,
        side: str,
        size: float,
        price: float,
        order_type: str = "GTC"
    ) -> Dict[str, Any]:
        """
        Place a limit order.

        Args:
            token_id: Outcome token ID
            side: "BUY" or "SELL"
            size: Order size in shares
            price: Limit price (0-1)
            order_type: GTC, GTD, FOK

        Returns:
            Order confirmation with order_id
        """
        await self.initialize()

        side_const = BUY if side.upper() == "BUY" else SELL

        order_args = OrderArgs(
            token_id=token_id,
            price=price,
            size=size,
            side=side_const,
        )

        loop = asyncio.get_event_loop()

        # Create and sign order
        signed_order = await loop.run_in_executor(
            None,
            lambda: self._client.create_order(order_args)
        )

        # Submit order
        result = await loop.run_in_executor(
            None,
            lambda: self._client.post_order(signed_order, order_type)
        )

        logger.info(
            f"Placed {side} order: {size} @ {price} for token {token_id[:8]}..."
        )

        return result

    async def place_market_order(
        self,
        token_id: str,
        side: str,
        size: float
    ) -> Dict[str, Any]:
        """
        Place a market order (IOC at best price).

        Args:
            token_id: Outcome token ID
            side: "BUY" or "SELL"
            size: Order size in shares

        Returns:
            Order confirmation
        """
        # Get current best price
        spread = await self.get_spread(token_id)

        # Use aggressive price for immediate fill
        if side.upper() == "BUY":
            price = float(spread["ask"])
        else:
            price = float(spread["bid"])

        # Use FOK (Fill or Kill) for market-like behavior
        return await self.place_limit_order(
            token_id=token_id,
            side=side,
            size=size,
            price=price,
            order_type="FOK"
        )

    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an open order."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.cancel(order_id)
        )

    async def cancel_all_orders(self) -> Dict[str, Any]:
        """Cancel all open orders."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.cancel_all()
        )

    async def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get all open orders."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._client.get_orders()
        )

        return result.get("data", [])

    async def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get order by ID."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self._client.get_order(order_id)
        )

    async def get_positions(self) -> List[Dict[str, Any]]:
        """Get all current positions."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._client.get_positions()
        )

        return result if isinstance(result, list) else []

    async def get_balance(self) -> Dict[str, Decimal]:
        """Get USDC balance."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._client.get_balance()
        )

        return {
            "available": Decimal(str(result.get("available", 0))),
            "locked": Decimal(str(result.get("locked", 0))),
            "total": Decimal(str(result.get("total", 0)))
        }

    async def get_trades(
        self,
        market_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get trade history."""
        await self.initialize()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._client.get_trades(market=market_id, limit=limit)
        )

        return result.get("data", [])
```

### 6.4 Risk Manager

```python
# src/risk/manager.py
from decimal import Decimal
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import logging
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class RiskLimits:
    """Risk limit configuration."""
    max_position_size_pct: Decimal = Decimal("0.10")      # 10% per position
    max_total_exposure_pct: Decimal = Decimal("0.80")     # 80% total exposure
    max_single_market_pct: Decimal = Decimal("0.20")      # 20% per market
    max_correlation_exposure: Decimal = Decimal("0.30")   # 30% correlated
    max_drawdown_pct: Decimal = Decimal("0.20")           # 20% max drawdown
    daily_loss_limit_pct: Decimal = Decimal("0.10")       # 10% daily loss
    min_liquidity_ratio: Decimal = Decimal("10.0")        # 10x position size
    max_slippage_pct: Decimal = Decimal("0.02")           # 2% max slippage
    min_win_rate: Decimal = Decimal("0.40")               # 40% minimum win rate
    max_consecutive_losses: int = 5                        # Pause after 5 losses


@dataclass
class RiskState:
    """Current risk state tracking."""
    peak_capital: Decimal = Decimal("0")
    current_drawdown: Decimal = Decimal("0")
    daily_pnl: Decimal = Decimal("0")
    daily_pnl_date: datetime = field(default_factory=datetime.utcnow)
    consecutive_losses: int = 0
    total_exposure: Decimal = Decimal("0")
    positions_by_market: Dict[str, Decimal] = field(default_factory=dict)
    is_paused: bool = False
    pause_reason: Optional[str] = None


class RiskManager:
    """
    Central risk management coordinator.

    Validates orders, calculates position sizes, monitors drawdown,
    and enforces risk limits.
    """

    def __init__(
        self,
        bot_id: str,
        limits: RiskLimits,
        initial_capital: Decimal
    ):
        self.bot_id = bot_id
        self.limits = limits
        self.state = RiskState(peak_capital=initial_capital)
        self._position_sizer = PositionSizer(limits)

    async def calculate_position_size(
        self,
        signal: Dict[str, Any],
        capital: Decimal,
        current_positions: List[Dict[str, Any]]
    ) -> Decimal:
        """
        Calculate safe position size using Kelly criterion with safety margins.

        Args:
            signal: Trading signal with predicted_prob and confidence
            capital: Current available capital
            current_positions: List of open positions

        Returns:
            Recommended position size in USD
        """
        if self.state.is_paused:
            logger.warning(f"Risk manager paused: {self.state.pause_reason}")
            return Decimal("0")

        return await self._position_sizer.calculate(
            signal=signal,
            capital=capital,
            current_positions=current_positions,
            risk_state=self.state
        )

    async def validate_order(
        self,
        order: Dict[str, Any],
        market_data: Dict[str, Any],
        capital: Decimal
    ) -> Tuple[bool, str]:
        """
        Validate order against risk rules.

        Args:
            order: Order details (size, price, side, market_id)
            market_data: Current market data including orderbook
            capital: Current capital

        Returns:
            Tuple of (is_valid, reason)
        """
        if self.state.is_paused:
            return False, f"Trading paused: {self.state.pause_reason}"

        order_size = Decimal(str(order["size"]))
        order_price = Decimal(str(order["price"]))
        order_value = order_size * order_price

        # Check position size limit
        max_position = capital * self.limits.max_position_size_pct
        if order_value > max_position:
            return False, f"Order exceeds max position size ({max_position})"

        # Check total exposure
        new_total_exposure = self.state.total_exposure + order_value
        max_exposure = capital * self.limits.max_total_exposure_pct
        if new_total_exposure > max_exposure:
            return False, f"Would exceed total exposure limit ({max_exposure})"

        # Check single market exposure
        market_id = order["market_id"]
        current_market_exposure = self.state.positions_by_market.get(
            market_id, Decimal("0")
        )
        new_market_exposure = current_market_exposure + order_value
        max_market = capital * self.limits.max_single_market_pct
        if new_market_exposure > max_market:
            return False, f"Would exceed single market limit ({max_market})"

        # Check liquidity
        orderbook = market_data.get("orderbook", {})
        available_liquidity = self._calculate_available_liquidity(
            orderbook,
            order["side"]
        )
        min_required = order_value * self.limits.min_liquidity_ratio
        if available_liquidity < min_required:
            return False, f"Insufficient liquidity (need {min_required})"

        # Check expected slippage
        expected_slippage = self._estimate_slippage(
            orderbook,
            order["side"],
            float(order_size)
        )
        if expected_slippage > float(self.limits.max_slippage_pct):
            return False, f"Expected slippage too high ({expected_slippage:.2%})"

        return True, "OK"

    async def check_drawdown(
        self,
        current_capital: Decimal
    ) -> Tuple[bool, Decimal]:
        """
        Check if drawdown limit exceeded.

        Args:
            current_capital: Current portfolio value

        Returns:
            Tuple of (exceeded, current_drawdown_pct)
        """
        # Update peak
        self.state.peak_capital = max(self.state.peak_capital, current_capital)

        if self.state.peak_capital == Decimal("0"):
            return False, Decimal("0")

        # Calculate drawdown
        drawdown = (
            (self.state.peak_capital - current_capital) /
            self.state.peak_capital
        )
        self.state.current_drawdown = drawdown

        exceeded = drawdown >= self.limits.max_drawdown_pct

        if exceeded and not self.state.is_paused:
            self._pause_trading(f"Max drawdown exceeded: {drawdown:.2%}")

        return exceeded, drawdown

    async def check_daily_loss(
        self,
        realized_pnl: Decimal,
        capital: Decimal
    ) -> Tuple[bool, Decimal]:
        """Check if daily loss limit exceeded."""
        today = datetime.utcnow().date()
        state_date = self.state.daily_pnl_date.date()

        # Reset for new day
        if today != state_date:
            self.state.daily_pnl = Decimal("0")
            self.state.daily_pnl_date = datetime.utcnow()

        self.state.daily_pnl += realized_pnl
        daily_loss_pct = abs(min(Decimal("0"), self.state.daily_pnl)) / capital

        exceeded = daily_loss_pct >= self.limits.daily_loss_limit_pct

        if exceeded and not self.state.is_paused:
            self._pause_trading(f"Daily loss limit exceeded: {daily_loss_pct:.2%}")

        return exceeded, daily_loss_pct

    async def record_trade_result(
        self,
        is_win: bool,
        pnl: Decimal
    ) -> None:
        """Record trade result for tracking."""
        if is_win:
            self.state.consecutive_losses = 0
        else:
            self.state.consecutive_losses += 1

            if self.state.consecutive_losses >= self.limits.max_consecutive_losses:
                self._pause_trading(
                    f"Max consecutive losses: {self.state.consecutive_losses}"
                )

    async def update_exposure(
        self,
        market_id: str,
        delta: Decimal
    ) -> None:
        """Update exposure tracking after trade."""
        self.state.total_exposure += delta

        current = self.state.positions_by_market.get(market_id, Decimal("0"))
        self.state.positions_by_market[market_id] = max(
            Decimal("0"),
            current + delta
        )

    def _pause_trading(self, reason: str) -> None:
        """Pause trading with reason."""
        self.state.is_paused = True
        self.state.pause_reason = reason
        logger.warning(f"Trading paused for bot {self.bot_id}: {reason}")

    def resume_trading(self) -> None:
        """Resume trading after manual review."""
        self.state.is_paused = False
        self.state.pause_reason = None
        logger.info(f"Trading resumed for bot {self.bot_id}")

    def _calculate_available_liquidity(
        self,
        orderbook: Dict[str, Any],
        side: str
    ) -> Decimal:
        """Calculate available liquidity on one side of book."""
        if side.upper() == "BUY":
            orders = orderbook.get("asks", [])
        else:
            orders = orderbook.get("bids", [])

        total = sum(
            float(o.get("size", 0)) * float(o.get("price", 0))
            for o in orders[:10]  # Top 10 levels
        )

        return Decimal(str(total))

    def _estimate_slippage(
        self,
        orderbook: Dict[str, Any],
        side: str,
        size: float
    ) -> float:
        """Estimate execution slippage for order size."""
        if side.upper() == "BUY":
            orders = orderbook.get("asks", [])
        else:
            orders = orderbook.get("bids", [])

        if not orders:
            return 1.0  # Max slippage if no orderbook

        best_price = float(orders[0].get("price", 0))
        remaining = size
        total_cost = 0.0

        for order in orders:
            order_size = float(order.get("size", 0))
            order_price = float(order.get("price", 0))

            fill_size = min(remaining, order_size)
            total_cost += fill_size * order_price
            remaining -= fill_size

            if remaining <= 0:
                break

        if size <= 0:
            return 0.0

        avg_price = total_cost / (size - remaining) if (size - remaining) > 0 else best_price
        slippage = abs(avg_price - best_price) / best_price if best_price > 0 else 0

        return slippage


class PositionSizer:
    """Calculate optimal position sizes."""

    def __init__(self, limits: RiskLimits):
        self.limits = limits

    async def calculate(
        self,
        signal: Dict[str, Any],
        capital: Decimal,
        current_positions: List[Dict[str, Any]],
        risk_state: RiskState
    ) -> Decimal:
        """
        Calculate position size using fractional Kelly criterion.

        Kelly formula: f = (p * b - q) / b
        where:
            p = probability of win
            q = 1 - p (probability of loss)
            b = odds (net return if win)
        """
        predicted_prob = float(signal.get("predicted_prob", 0.5))
        current_price = float(signal.get("current_price", 0.5))
        confidence = float(signal.get("confidence", 0.5))

        # Validate inputs
        if current_price <= 0 or current_price >= 1:
            return Decimal("0")

        # Calculate Kelly fraction
        p = predicted_prob
        q = 1 - p

        # Odds: if we buy at current_price, we get 1/current_price if win
        b = (1 / current_price) - 1

        if b <= 0:
            return Decimal("0")

        kelly = (p * b - q) / b

        # Apply fractional Kelly (use 25% of Kelly for safety)
        kelly = max(0, kelly) * 0.25

        # Scale by confidence
        kelly *= confidence

        # Apply position size cap
        kelly = min(kelly, float(self.limits.max_position_size_pct))

        # Calculate remaining capacity
        total_exposure = sum(
            Decimal(str(p.get("value", 0)))
            for p in current_positions
        )
        remaining_capacity = (
            capital * self.limits.max_total_exposure_pct - total_exposure
        )

        # Final position size
        position_size = min(
            capital * Decimal(str(kelly)),
            remaining_capacity,
            capital * self.limits.max_position_size_pct
        )

        return max(Decimal("0"), position_size)
```

### 6.5 Weekly Profit Extraction

```python
# src/profit/withdrawal.py
from decimal import Decimal
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

from src.db.repositories.snapshot import SnapshotRepository
from src.db.repositories.withdrawal import WithdrawalRepository
from src.wallet.manager import WalletManager

logger = logging.getLogger(__name__)


class ProfitManager:
    """
    Manages profit calculation and automated withdrawals.

    Calculates weekly P&L, determines withdrawable profit,
    and executes on-chain withdrawals.
    """

    def __init__(
        self,
        bot_config: Dict[str, Any],
        wallet_manager: WalletManager,
        snapshot_repo: SnapshotRepository,
        withdrawal_repo: WithdrawalRepository
    ):
        self.config = bot_config
        self.wallet = wallet_manager
        self.snapshots = snapshot_repo
        self.withdrawals = withdrawal_repo

    async def calculate_weekly_profit(self) -> Dict[str, Any]:
        """
        Calculate profit for the past week.

        Returns:
            Dict with profit breakdown and metrics
        """
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=7)

        # Get closest snapshots to start/end dates
        start_snapshot = await self.snapshots.get_closest_snapshot(
            bot_id=self.config["id"],
            target_date=start_date
        )
        end_snapshot = await self.snapshots.get_closest_snapshot(
            bot_id=self.config["id"],
            target_date=end_date
        )

        if not start_snapshot or not end_snapshot:
            return {
                "error": "Insufficient snapshot data",
                "period_start": start_date,
                "period_end": end_date
            }

        starting_capital = Decimal(str(start_snapshot["ending_capital"]))
        ending_capital = Decimal(str(end_snapshot["ending_capital"]))

        # Get deposits and withdrawals during period
        deposits = await self.withdrawals.get_deposits_in_period(
            bot_id=self.config["id"],
            start_date=start_date,
            end_date=end_date
        )
        prior_withdrawals = await self.withdrawals.get_withdrawals_in_period(
            bot_id=self.config["id"],
            start_date=start_date,
            end_date=end_date
        )

        deposit_total = sum(Decimal(str(d["amount"])) for d in deposits)
        withdrawal_total = sum(Decimal(str(w["amount"])) for w in prior_withdrawals)

        # Net profit = ending - starting - deposits + withdrawals
        gross_profit = ending_capital - starting_capital
        net_profit = gross_profit - deposit_total + withdrawal_total

        # Calculate metrics
        return_pct = (
            (net_profit / starting_capital * 100)
            if starting_capital > 0
            else Decimal("0")
        )

        # Get trade stats for period
        trades = await self.snapshots.get_trades_in_period(
            bot_id=self.config["id"],
            start_date=start_date,
            end_date=end_date
        )

        winning_trades = [t for t in trades if t.get("pnl", 0) > 0]
        win_rate = (
            len(winning_trades) / len(trades) * 100
            if trades
            else 0
        )

        return {
            "period_start": start_date,
            "period_end": end_date,
            "starting_capital": starting_capital,
            "ending_capital": ending_capital,
            "gross_profit": gross_profit,
            "deposits": deposit_total,
            "withdrawals": withdrawal_total,
            "net_profit": net_profit,
            "return_pct": return_pct,
            "num_trades": len(trades),
            "win_rate": win_rate,
            "is_profitable": net_profit > 0
        }

    async def calculate_withdrawable_amount(
        self,
        profit_report: Dict[str, Any]
    ) -> Decimal:
        """
        Calculate safe withdrawal amount.

        Rules:
        1. Only withdraw from net profit (not principal)
        2. Maintain minimum reserve for active positions
        3. Apply configured withdrawal percentage
        """
        if profit_report.get("error"):
            return Decimal("0")

        net_profit = profit_report["net_profit"]

        if net_profit <= 0:
            return Decimal("0")

        # Apply withdrawal percentage (e.g., 50% of profit)
        withdrawal_pct = Decimal(str(self.config.get("profit_withdrawal_pct", 50))) / 100
        base_withdrawal = net_profit * withdrawal_pct

        # Ensure minimum reserve (50% of initial capital)
        min_reserve = Decimal(str(self.config["initial_capital"])) * Decimal("0.5")
        ending_capital = profit_report["ending_capital"]

        available_for_withdrawal = max(
            Decimal("0"),
            ending_capital - min_reserve
        )

        withdrawal_amount = min(base_withdrawal, available_for_withdrawal)

        # Minimum withdrawal threshold ($1)
        if withdrawal_amount < Decimal("1.0"):
            return Decimal("0")

        return withdrawal_amount

    async def execute_withdrawal(
        self,
        profit_report: Dict[str, Any],
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Execute profit withdrawal.

        Args:
            profit_report: Output from calculate_weekly_profit
            force: Skip validation checks

        Returns:
            Withdrawal result with tx_hash
        """
        if profit_report.get("error"):
            return {
                "status": "error",
                "reason": profit_report["error"]
            }

        withdrawal_amount = await self.calculate_withdrawable_amount(profit_report)

        if withdrawal_amount <= 0:
            return {
                "status": "skipped",
                "reason": "No profit available for withdrawal"
            }

        # Get withdrawal address
        withdrawal_address = self.config.get("withdrawal_address")
        if not withdrawal_address:
            withdrawal_address = self.config.get("wallet_address")

        try:
            # Execute on-chain withdrawal
            tx_hash = await self.wallet.withdraw_usdc(
                amount=withdrawal_amount,
                to_address=withdrawal_address
            )

            # Record withdrawal
            withdrawal_record = await self.withdrawals.create(
                bot_id=self.config["id"],
                amount=withdrawal_amount,
                tx_hash=tx_hash,
                withdrawal_type="profit",
                period_start=profit_report["period_start"],
                period_end=profit_report["period_end"],
                gross_profit=profit_report["gross_profit"]
            )

            logger.info(
                f"Executed withdrawal: {withdrawal_amount} USDC, "
                f"tx: {tx_hash}"
            )

            return {
                "status": "success",
                "amount": withdrawal_amount,
                "tx_hash": tx_hash,
                "withdrawal_id": withdrawal_record["id"],
                "remaining_capital": profit_report["ending_capital"] - withdrawal_amount,
                "period": {
                    "start": profit_report["period_start"],
                    "end": profit_report["period_end"]
                }
            }

        except Exception as e:
            logger.error(f"Withdrawal failed: {e}")
            return {
                "status": "failed",
                "reason": str(e),
                "amount": withdrawal_amount
            }

    async def get_withdrawal_history(
        self,
        limit: int = 10
    ) -> list[Dict[str, Any]]:
        """Get recent withdrawal history."""
        return await self.withdrawals.get_by_bot(
            bot_id=self.config["id"],
            limit=limit
        )

    async def get_profit_summary(self) -> Dict[str, Any]:
        """Get overall profit summary since inception."""
        all_withdrawals = await self.withdrawals.get_by_bot(
            bot_id=self.config["id"],
            limit=1000
        )

        total_withdrawn = sum(
            Decimal(str(w["amount"]))
            for w in all_withdrawals
            if w["status"] == "success"
        )

        # Get current capital
        latest_snapshot = await self.snapshots.get_latest(
            bot_id=self.config["id"]
        )

        current_capital = (
            Decimal(str(latest_snapshot["ending_capital"]))
            if latest_snapshot
            else Decimal(str(self.config["initial_capital"]))
        )

        initial_capital = Decimal(str(self.config["initial_capital"]))

        # Total value = current capital + withdrawn
        total_value = current_capital + total_withdrawn
        total_profit = total_value - initial_capital
        total_return_pct = (
            (total_profit / initial_capital * 100)
            if initial_capital > 0
            else Decimal("0")
        )

        return {
            "initial_capital": initial_capital,
            "current_capital": current_capital,
            "total_withdrawn": total_withdrawn,
            "total_value": total_value,
            "total_profit": total_profit,
            "total_return_pct": total_return_pct,
            "num_withdrawals": len(all_withdrawals)
        }
```

### 6.6 LLM Agent for Market Analysis

```python
# src/ai/llm_agent.py
from typing import Dict, Any, List, Optional
import json
import logging
from datetime import datetime

from anthropic import AsyncAnthropic

from src.config import settings

logger = logging.getLogger(__name__)


class MarketAnalysisAgent:
    """
    LLM-powered agent for market analysis and trading insights.

    Uses Claude to analyze news, assess market sentiment,
    and provide trading recommendations.
    """

    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = "claude-sonnet-4-20250514"
        self.max_tokens = 2000

    async def analyze_market(
        self,
        market: Dict[str, Any],
        news: List[Dict[str, Any]],
        price_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze a prediction market with LLM.

        Args:
            market: Market details (question, outcomes, current prices)
            news: Recent relevant news articles
            price_history: Historical price data

        Returns:
            Analysis with probability estimates and reasoning
        """
        prompt = self._build_analysis_prompt(market, news, price_history)

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                system=self._get_system_prompt()
            )

            # Parse structured response
            result = self._parse_analysis_response(response.content[0].text)
            result["market_id"] = market["id"]
            result["analyzed_at"] = datetime.utcnow().isoformat()

            return result

        except Exception as e:
            logger.error(f"Market analysis failed: {e}")
            return {
                "error": str(e),
                "market_id": market["id"]
            }

    async def analyze_news_impact(
        self,
        news_article: Dict[str, Any],
        related_markets: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze how a news article might impact related markets.

        Args:
            news_article: News content and metadata
            related_markets: Markets that might be affected

        Returns:
            Impact assessment for each market
        """
        prompt = f"""Analyze how this news might impact the following prediction markets.

NEWS ARTICLE:
Title: {news_article.get('title', 'N/A')}
Source: {news_article.get('source', 'N/A')}
Published: {news_article.get('published_at', 'N/A')}
Content: {news_article.get('content', 'N/A')[:2000]}

RELATED MARKETS:
{json.dumps([{
    'id': m['id'],
    'question': m['question'],
    'current_yes_price': m.get('yes_price', 0.5)
} for m in related_markets], indent=2)}

For each market, provide:
1. Impact direction (bullish/bearish/neutral)
2. Impact magnitude (high/medium/low/none)
3. Affected outcome (yes/no)
4. Brief reasoning

Respond in JSON format:
{{
    "impacts": [
        {{
            "market_id": "...",
            "direction": "bullish|bearish|neutral",
            "magnitude": "high|medium|low|none",
            "affected_outcome": "yes|no",
            "reasoning": "..."
        }}
    ],
    "overall_confidence": 0.0-1.0
}}"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            return json.loads(
                response.content[0].text.strip()
                .replace("```json", "")
                .replace("```", "")
            )

        except Exception as e:
            logger.error(f"News impact analysis failed: {e}")
            return {"error": str(e), "impacts": []}

    async def generate_trade_reasoning(
        self,
        signal: Dict[str, Any],
        market: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """Generate human-readable reasoning for a trade decision."""
        prompt = f"""Generate a concise trading rationale for this signal.

MARKET: {market.get('question', 'N/A')}
SIGNAL TYPE: {signal.get('signal_type', 'N/A')}
DIRECTION: {signal.get('direction', 'N/A')}
PREDICTED PROBABILITY: {signal.get('predicted_prob', 'N/A')}
CURRENT PRICE: {context.get('current_price', 'N/A')}
CONFIDENCE: {signal.get('confidence', 'N/A')}

STRATEGY DATA:
{json.dumps(signal.get('reasoning', {}), indent=2)}

Write a 2-3 sentence explanation suitable for trade logging."""

        try:
            response = await self.client.messages.create(
                model="claude-haiku-4-20250514",  # Use smaller model for simple task
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}]
            )

            return response.content[0].text.strip()

        except Exception as e:
            logger.error(f"Trade reasoning generation failed: {e}")
            return f"Signal: {signal.get('signal_type')} {signal.get('direction')}"

    def _get_system_prompt(self) -> str:
        return """You are an expert prediction market analyst. Your role is to:

1. Analyze prediction markets objectively using all available information
2. Estimate probabilities based on evidence, not speculation
3. Identify mispriced markets where current prices don't reflect true probabilities
4. Provide clear reasoning for your assessments

Guidelines:
- Be calibrated: if you say something is 70% likely, it should happen ~70% of the time
- Acknowledge uncertainty when information is limited
- Consider base rates and reference classes
- Watch for common biases (recency, availability, anchoring)
- Factor in market-specific dynamics (liquidity, time to resolution)

Always respond with structured analysis that can be parsed programmatically."""

    def _build_analysis_prompt(
        self,
        market: Dict[str, Any],
        news: List[Dict[str, Any]],
        price_history: List[Dict[str, Any]]
    ) -> str:
        # Format price history
        price_summary = ""
        if price_history:
            recent = price_history[-24:]  # Last 24 data points
            prices = [p.get("close", 0.5) for p in recent]
            price_summary = f"""
PRICE HISTORY (last 24 periods):
- Current: {prices[-1]:.3f}
- High: {max(prices):.3f}
- Low: {min(prices):.3f}
- Change: {((prices[-1] - prices[0]) / prices[0] * 100):.1f}%
"""

        # Format news
        news_summary = "\n".join([
            f"- [{n.get('source', 'Unknown')}] {n.get('title', 'N/A')}"
            for n in news[:5]
        ]) if news else "No recent news available."

        return f"""Analyze this prediction market and provide probability estimates.

MARKET QUESTION: {market.get('question', 'N/A')}

OUTCOMES:
{json.dumps(market.get('outcomes', []), indent=2)}

CURRENT PRICES:
- Yes: {market.get('yes_price', 0.5):.3f}
- No: {market.get('no_price', 0.5):.3f}

{price_summary}

RECENT NEWS:
{news_summary}

MARKET METADATA:
- End Date: {market.get('end_date', 'N/A')}
- Volume 24h: ${market.get('volume_24h', 0):,.0f}
- Category: {market.get('category', 'N/A')}

Provide your analysis in this JSON format:
{{
    "estimated_yes_probability": 0.0-1.0,
    "confidence": 0.0-1.0,
    "edge_vs_market": -1.0 to 1.0,
    "recommendation": "buy_yes|buy_no|hold|avoid",
    "key_factors": ["factor1", "factor2", ...],
    "risks": ["risk1", "risk2", ...],
    "reasoning": "Your detailed analysis..."
}}"""

    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response into structured format."""
        try:
            # Extract JSON from response
            clean_text = (
                response_text.strip()
                .replace("```json", "")
                .replace("```", "")
            )
            return json.loads(clean_text)
        except json.JSONDecodeError:
            # Return raw text if not valid JSON
            return {
                "raw_response": response_text,
                "parse_error": True
            }
```

---

## 7. Configuration

### Environment Variables (.env.example)

```bash
# =============================================================================
# APPLICATION
# =============================================================================
APP_ENV=development
DEBUG=true
SECRET_KEY=your-secret-key-change-in-production
LOG_LEVEL=INFO

# =============================================================================
# DATABASE
# =============================================================================
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/polymarket_bot
TIMESCALE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/polymarket_ts
REDIS_URL=redis://localhost:6379/0

# =============================================================================
# WALLET CONFIGURATION
# =============================================================================
# WARNING: Use encrypted storage in production (AWS KMS, HashiCorp Vault)
WALLET_PRIVATE_KEY=0x...your_private_key_here
WALLET_ADDRESS=0x...your_wallet_address

# Optional: separate withdrawal address
WITHDRAWAL_ADDRESS=0x...

# =============================================================================
# POLYMARKET
# =============================================================================
POLYMARKET_API_HOST=https://clob.polymarket.com
POLYMARKET_WS_HOST=wss://ws-subscriptions-clob.polymarket.com

# =============================================================================
# POLYGON (MATIC) BLOCKCHAIN
# =============================================================================
# Get free API key from https://www.alchemy.com/
POLYGON_RPC_URL=https://polygon-mainnet.g.alchemy.com/v2/YOUR_ALCHEMY_KEY
POLYGON_CHAIN_ID=137

# Gas settings
MAX_GAS_PRICE_GWEI=100
GAS_PRICE_MULTIPLIER=1.1

# =============================================================================
# AI/ML SERVICES
# =============================================================================
# Anthropic Claude API
ANTHROPIC_API_KEY=sk-ant-...

# OpenAI (optional, for embeddings)
OPENAI_API_KEY=sk-...

# =============================================================================
# NEWS AND DATA SOURCES
# =============================================================================
# NewsAPI.org
NEWS_API_KEY=...

# Twitter/X API (optional)
TWITTER_BEARER_TOKEN=...

# =============================================================================
# NOTIFICATIONS
# =============================================================================
# Telegram Bot
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...

# Discord Webhook (optional)
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...

# =============================================================================
# MONITORING
# =============================================================================
PROMETHEUS_PORT=9090
GRAFANA_ADMIN_PASSWORD=admin

# Sentry (optional)
SENTRY_DSN=...

# =============================================================================
# TRADING LIMITS (Safety Defaults)
# =============================================================================
MAX_POSITION_SIZE_PCT=10
MAX_TOTAL_EXPOSURE_PCT=80
MAX_SINGLE_MARKET_PCT=20
MAX_DRAWDOWN_PCT=20
DAILY_LOSS_LIMIT_PCT=10
MIN_CAPITAL_USD=5

# =============================================================================
# PROFIT MANAGEMENT
# =============================================================================
PROFIT_WITHDRAWAL_PCT=50
WITHDRAWAL_FREQUENCY=weekly
MIN_WITHDRAWAL_USD=1.0
RESERVE_PCT=50

# =============================================================================
# CELERY TASK QUEUE
# =============================================================================
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

### Docker Compose (docker-compose.yml)

```yaml
version: '3.8'

services:
  # ==========================================================================
  # MAIN APPLICATION
  # ==========================================================================
  app:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/polymarket_bot
      - TIMESCALE_URL=postgresql+asyncpg://postgres:postgres@timescale:5432/polymarket_ts
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
      timescale:
        condition: service_healthy
    volumes:
      - ./src:/app/src
      - ./alembic:/app/alembic
    command: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
    restart: unless-stopped

  # ==========================================================================
  # CELERY WORKERS
  # ==========================================================================
  celery_worker:
    build:
      context: .
      dockerfile: Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/polymarket_bot
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
    env_file:
      - .env
    depends_on:
      - db
      - redis
    command: celery -A tasks.celery_app worker --loglevel=info --concurrency=4
    restart: unless-stopped

  celery_beat:
    build:
      context: .
      dockerfile: Dockerfile.worker
    environment:
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
    env_file:
      - .env
    depends_on:
      - redis
    command: celery -A tasks.celery_app beat --loglevel=info
    restart: unless-stopped

  # ==========================================================================
  # DATABASES
  # ==========================================================================
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: polymarket_bot
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init_db.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  timescale:
    image: timescale/timescaledb:latest-pg15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: polymarket_ts
    ports:
      - "5433:5432"
    volumes:
      - timescale_data:/var/lib/postgresql/data
      - ./scripts/init_timescale.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  # ==========================================================================
  # MONITORING
  # ==========================================================================
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_ADMIN_PASSWORD:-admin}
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources
    depends_on:
      - prometheus
    restart: unless-stopped

  # ==========================================================================
  # OPTIONAL: FRONTEND DASHBOARD
  # ==========================================================================
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:5173"
    volumes:
      - ./frontend/src:/app/src
    environment:
      - VITE_API_URL=http://localhost:8000
    depends_on:
      - app
    profiles:
      - frontend

volumes:
  postgres_data:
  timescale_data:
  redis_data:
  prometheus_data:
  grafana_data:

networks:
  default:
    name: polymarket_network
```

### Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml poetry.lock* ./
RUN pip install poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-dev --no-interaction --no-ansi

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 botuser && chown -R botuser:botuser /app
USER botuser

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 8. Deployment Strategy

### Phase 1: Local Development (Week 1-2)

**Goals:**
- Set up development environment
- Implement core Polymarket integration
- Build basic backtesting framework

**Tasks:**
- [ ] Initialize project structure
- [ ] Set up Docker Compose environment
- [ ] Implement Polymarket CLOB client
- [ ] Create database schema and migrations
- [ ] Build data ingestion pipeline
- [ ] Implement 2-3 basic strategies (momentum, mean reversion)
- [ ] Create backtesting engine
- [ ] Add unit tests for core components

**Deliverables:**
- Working local environment
- Ability to fetch market data
- Backtest results for basic strategies

---

### Phase 2: Paper Trading (Week 3-4)

**Goals:**
- Validate strategies with live data
- Build monitoring infrastructure
- Implement risk management

**Tasks:**
- [ ] Implement paper trading mode
- [ ] Connect real-time market data feed
- [ ] Build risk manager with position sizing
- [ ] Create daily snapshot system
- [ ] Set up Prometheus/Grafana monitoring
- [ ] Implement Telegram notifications
- [ ] Add API endpoints for monitoring
- [ ] Create basic CLI for bot control

**Deliverables:**
- Paper trading running 24/7
- Dashboard with live performance metrics
- Alert system for key events

---

### Phase 3: Live Trading - Minimal (Week 5-6)

**Goals:**
- Deploy with minimal capital
- Validate end-to-end execution
- Establish operational procedures

**Tasks:**
- [ ] Security audit of wallet management
- [ ] Implement circuit breakers
- [ ] Deploy with $10 USDC
- [ ] Run single conservative strategy
- [ ] Manual oversight mode (approval required)
- [ ] Daily P&L review process
- [ ] Create runbooks for common issues
- [ ] Implement audit logging

**Deliverables:**
- Live trading with real funds
- Documented operational procedures
- Emergency shutdown capability

---

### Phase 4: AI Enhancement (Week 7-8)

**Goals:**
- Add AI-powered analysis
- Implement strategy optimization
- Enable automated profit extraction

**Tasks:**
- [ ] Integrate Claude for market analysis
- [ ] Build news ingestion pipeline
- [ ] Implement Optuna strategy optimizer
- [ ] Create meta-learner for strategy selection
- [ ] Build weekly profit calculation
- [ ] Implement automated withdrawals
- [ ] Add sentiment analysis strategy
- [ ] Performance attribution reporting

**Deliverables:**
- AI-enhanced trading decisions
- Automated weekly profit extraction
- Optimized strategy parameters

---

### Phase 5: Scale & Automate (Week 9+)

**Goals:**
- Increase capital gradually
- Full automation
- Production hardening

**Tasks:**
- [ ] Deploy to cloud (Railway/Fly.io)
- [ ] Implement multi-strategy portfolio
- [ ] Add more sophisticated strategies
- [ ] Scale capital based on performance
- [ ] Implement A/B testing for strategies
- [ ] Build admin dashboard
- [ ] Set up CI/CD pipeline
- [ ] Disaster recovery procedures

**Scaling Milestones:**
- $10 → $50: After 2 weeks profitable paper trading
- $50 → $100: After 2 weeks live with positive returns
- $100 → $500: After 4 weeks with >10% returns
- $500+: Based on risk-adjusted performance

---

## 9. Cost Estimates

### Monthly Operating Costs

| Item | Low | Medium | High | Notes |
|------|-----|--------|------|-------|
| **Infrastructure** |
| VPS (2 CPU, 4GB RAM) | $20 | $40 | $80 | Railway/Fly.io/DigitalOcean |
| PostgreSQL managed | $0 | $15 | $50 | Can use VPS for low tier |
| Redis managed | $0 | $10 | $30 | Can use VPS for low tier |
| **APIs** |
| Alchemy RPC | $0 | $0 | $49 | Free tier sufficient |
| Anthropic Claude | $10 | $30 | $100 | Based on usage |
| NewsAPI | $0 | $0 | $449 | Free tier for dev |
| **Other** |
| Domain + SSL | $1 | $1 | $2 | Cloudflare free SSL |
| Monitoring (Grafana Cloud) | $0 | $0 | $50 | Self-hosted free |
| **Total** | **$31** | **$96** | **$810** |

### Recommended Starting Configuration

**Minimal Setup (~$20-40/month):**
- Single VPS with Docker (all services)
- Self-hosted PostgreSQL, Redis
- Free tier APIs
- $10 trading capital

**Production Setup (~$100-150/month):**
- Dedicated app server
- Managed PostgreSQL
- Managed Redis
- Claude API for analysis
- $100-500 trading capital

---

## 10. Risk Warnings

### Regulatory Risks

1. **Jurisdiction**: Polymarket has restrictions for US users. Verify compliance with your local laws.
2. **Tax Implications**: Trading gains may be taxable. Consult a tax professional.
3. **KYC/AML**: Some jurisdictions require identity verification for trading.

### Technical Risks

1. **Smart Contract Risk**: Funds held in Polymarket smart contracts could be vulnerable to bugs or exploits.
2. **API Reliability**: Polymarket API may experience downtime or rate limiting.
3. **API Changes**: API contracts may change without notice, breaking integrations.
4. **Network Issues**: Polygon network congestion can delay transactions.

### Market Risks

1. **Liquidity Risk**: Low-volume markets may have wide spreads and slippage.
2. **Resolution Risk**: Markets may resolve unexpectedly or be disputed.
3. **Correlation Risk**: Multiple positions may be correlated, amplifying losses.
4. **Model Risk**: Strategies may underperform or fail in changing conditions.

### Security Risks

1. **Private Key Security**: Compromised keys = total fund loss. Use:
   - Hardware wallets for significant amounts
   - Encrypted storage (AWS KMS, HashiCorp Vault)
   - Minimal hot wallet balance
2. **Server Security**: Harden servers, use firewalls, keep software updated.
3. **API Key Leakage**: Never commit keys to git. Use environment variables.

### Operational Risks

1. **Monitoring Gaps**: Ensure 24/7 monitoring for critical issues.
2. **Manual Intervention**: Have procedures for emergency shutdowns.
3. **Backup Systems**: Regular database backups, disaster recovery plan.

---

## Appendix A: API Reference

### Internal API Endpoints

```
# Bot Management
POST   /api/v1/bots                  Create new bot
GET    /api/v1/bots                  List all bots
GET    /api/v1/bots/{id}             Get bot details
PATCH  /api/v1/bots/{id}             Update bot config
DELETE /api/v1/bots/{id}             Delete bot
POST   /api/v1/bots/{id}/start       Start bot
POST   /api/v1/bots/{id}/stop        Stop bot
POST   /api/v1/bots/{id}/pause       Pause trading

# Strategies
GET    /api/v1/bots/{id}/strategies  List strategies
POST   /api/v1/bots/{id}/strategies  Add strategy
PATCH  /api/v1/strategies/{id}       Update strategy
DELETE /api/v1/strategies/{id}       Remove strategy

# Positions & Orders
GET    /api/v1/bots/{id}/positions   Get open positions
GET    /api/v1/bots/{id}/orders      Get order history
POST   /api/v1/bots/{id}/orders      Manual order

# Analytics
GET    /api/v1/bots/{id}/performance Get performance metrics
GET    /api/v1/bots/{id}/snapshots   Get daily snapshots
GET    /api/v1/bots/{id}/trades      Get trade history

# Profits
GET    /api/v1/bots/{id}/profit      Get profit summary
POST   /api/v1/bots/{id}/withdraw    Trigger withdrawal

# Markets
GET    /api/v1/markets               List markets
GET    /api/v1/markets/{id}          Get market details
GET    /api/v1/markets/{id}/analysis Get AI analysis
```

---

## Appendix B: Monitoring Queries

### Key Grafana Panels

```sql
-- Daily P&L
SELECT
    snapshot_date,
    total_pnl,
    realized_pnl,
    unrealized_pnl
FROM daily_snapshots
WHERE bot_id = $bot_id
ORDER BY snapshot_date DESC
LIMIT 30;

-- Win Rate by Strategy
SELECT
    s.name as strategy,
    COUNT(*) as trades,
    SUM(CASE WHEN p.close_reason = 'profit_target' THEN 1 ELSE 0 END)::float / COUNT(*) as win_rate
FROM positions p
JOIN strategies s ON p.strategy_id = s.id
WHERE p.status = 'closed'
GROUP BY s.name;

-- Exposure by Market
SELECT
    m.question,
    SUM(p.quantity * p.current_price) as exposure
FROM positions p
JOIN markets m ON p.market_id = m.id
WHERE p.status = 'open'
GROUP BY m.question
ORDER BY exposure DESC;
```

---

## Appendix C: Useful Commands

```bash
# Development
make dev                    # Start development environment
make test                   # Run tests
make lint                   # Run linters
make migrate                # Run database migrations

# Operations
make logs                   # View all logs
make logs-app               # View app logs
make shell                  # Open app shell
make db-shell               # Open database shell

# Deployment
make build                  # Build Docker images
make deploy                 # Deploy to production
make rollback               # Rollback last deployment

# Maintenance
make backup                 # Backup database
make restore                # Restore database
make cleanup                # Clean old data
```

---

*Document Version: 1.0*
*Last Updated: 2024*
