# PolyTrader - AI Trading Platform for Polymarket

## Project Overview

PolyTrader is an AI-powered trading platform for Polymarket prediction markets. It combines autonomous AI agents with systematic forecasting methodologies to analyze markets, make trading decisions, and manage positions.

**Repository Structure:**
```
portymarket/
├── src/                    # Python backend (FastAPI)
│   ├── agent/              # AI Agent system
│   ├── api/                # REST API routes
│   ├── db/                 # Database models & migrations
│   ├── services/           # Business logic services
│   └── config.py           # Application configuration
├── frontend/               # Next.js 14 dashboard
│   ├── src/app/            # App Router pages
│   ├── src/components/     # React components
│   └── src/lib/            # Utilities, API client, stores
├── data/                   # Agent memory & data storage
└── alembic/                # Database migrations
```

---

## Current Status

### Completed Phases

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Project Foundation & Database | ✅ Complete |
| Phase 2 | Core Trading Infrastructure | ✅ Complete |
| Phase 3 | API & Backend Services | ✅ Complete |
| Phase 4 | Frontend Dashboard | ✅ Complete |
| Phase 5 | Multi-LLM & Polish | 🔄 In Progress |

### Running Services

| Service | Port | Status |
|---------|------|--------|
| Backend API | 8888 | Running |
| Frontend | 8889 | Running |
| PostgreSQL | 5432 | Running |
| Redis | 6379 | Running |

---

## Features

### 1. AI Agent System

#### Multi-LLM Support
The platform supports multiple LLM providers with automatic fallback:

| Provider | Models | Status |
|----------|--------|--------|
| **Groq** (Primary) | llama-3.3-70b-versatile, llama-3.1-8b-instant, mixtral-8x7b | ✅ Active |
| OpenAI | gpt-4-turbo, gpt-3.5-turbo | ✅ Available |
| Anthropic | claude-3-5-sonnet, claude-3-opus | ✅ Available |
| Ollama | llama3, mistral (local) | ✅ Available |

**Fallback Chain:** When rate limits or errors occur, the system automatically switches to the next available provider.

#### Agent Personalities
Each agent can be configured with different trading personalities:

- **Superforecaster** (default): Uses systematic forecasting with base rates, Fermi estimation, and probabilistic thinking
- **Aggressive**: Takes larger positions, acts decisively on opportunities
- **Conservative**: Prioritizes capital preservation, smaller positions
- **Contrarian**: Looks for mispricings where sentiment diverges from fundamentals

#### Agent Tools
Agents have access to various tools for gathering information and executing actions:

**Trading Tools:**
- `get_markets` - Browse available prediction markets
- `get_market_details` - Get detailed market information
- `get_positions` - View current positions
- `get_balance` - Check available capital
- `place_order` - Execute trades (paper/live)
- `cancel_order` - Cancel pending orders

**Research Tools:**
- `web_search` - Search the web for information
- `get_news` - Fetch recent news articles
- `calculate` - Perform calculations

**Memory Tools:**
- `save_memory` - Store insights for future reference
- `search_memory` - Retrieve relevant past information
- `update_memory` - Update existing memory entries

#### Memory System
File-based memory system for each agent:
- **Session History**: JSONL files tracking conversation turns
- **Long-term Memory**: Markdown files with searchable insights
- **Context Window Guard**: Automatic compaction when approaching token limits

### 2. Trading Infrastructure

#### Bot Configuration
- Multiple bots with separate capital pools
- Paper trading mode (default) for testing
- Live trading mode with real execution
- Risk limits (max position size, max drawdown, daily loss limits)

#### Order Management
- Limit and market orders
- Order status tracking (pending, filled, cancelled, expired)
- Position tracking with P&L calculation

#### Polymarket Integration
- Market data fetching via CLOB API
- Orderbook visualization
- Price tracking and updates
- Trade execution (mock mode available without py-clob-client)

### 3. Frontend Dashboard

#### Tech Stack
- **Framework**: Next.js 14 with App Router
- **Styling**: Tailwind CSS with Binance-inspired dark theme
- **State**: Zustand (client) + React Query (server)
- **Charts**: Recharts + lightweight-charts
- **Auth**: NextAuth with wallet connection (wagmi/viem)

#### Theme Colors (Binance Dark)
```css
Background:    #0b0e11 (primary), #1e2329 (secondary), #2b3139 (tertiary)
Foreground:    #eaecef (primary), #848e9c (muted)
Accent:        #f0b90b (yellow/gold)
Success:       #0ecb81 (green)
Danger:        #f6465d (red)
```

#### Pages

| Route | Description |
|-------|-------------|
| `/` | Dashboard with portfolio overview, stats, active bots |
| `/bots` | Bot management - list, create, configure |
| `/bots/[id]` | Bot detail with positions, strategies, performance |
| `/agents` | Agent list with status and configuration |
| `/agents/[id]` | Agent detail with chat interface |
| `/strategies` | Strategy management |
| `/markets` | Market browser with search and filters |
| `/positions` | Open and closed positions |
| `/analytics` | Performance charts and statistics |
| `/settings` | Application settings |

#### Components
- Responsive sidebar navigation
- Real-time data polling (configurable intervals)
- Toast notifications (Sonner)
- Form validation (React Hook Form + Zod)
- Loading states and error boundaries

### 4. API Endpoints

#### Bots
```
GET    /api/v1/bots              # List all bots
POST   /api/v1/bots              # Create bot
GET    /api/v1/bots/{id}         # Get bot details
PATCH  /api/v1/bots/{id}         # Update bot
DELETE /api/v1/bots/{id}         # Delete bot
POST   /api/v1/bots/{id}/start   # Start bot
POST   /api/v1/bots/{id}/stop    # Stop bot
```

#### Agents
```
GET    /api/v1/agents            # List all agents
POST   /api/v1/agents            # Create agent
GET    /api/v1/agents/{id}       # Get agent details
PATCH  /api/v1/agents/{id}       # Update agent
DELETE /api/v1/agents/{id}       # Delete agent
POST   /api/v1/agents/{id}/message  # Send message to agent
GET    /api/v1/agents/{id}/history  # Get chat history
GET    /api/v1/agents/{id}/status   # Get agent status
```

#### Markets
```
GET    /api/v1/markets           # List markets
POST   /api/v1/markets/sync      # Sync from Polymarket
GET    /api/v1/markets/{id}      # Get market details
GET    /api/v1/markets/{id}/orderbook  # Get orderbook
```

#### Positions & Orders
```
GET    /api/v1/positions         # List positions
GET    /api/v1/orders            # List orders
POST   /api/v1/orders            # Create order
DELETE /api/v1/orders/{id}       # Cancel order
```

#### Analytics
```
GET    /api/v1/analytics/performance  # Performance metrics
GET    /api/v1/analytics/snapshots    # Daily snapshots
GET    /api/v1/withdrawals            # Withdrawal history
POST   /api/v1/withdrawals            # Request withdrawal
```

---

## Technical Details

### Database Schema

**Core Tables:**
- `users` - User accounts
- `bot_configs` - Bot configurations
- `agents` - AI agent configurations
- `strategies` - Trading strategies
- `markets` - Polymarket markets cache
- `market_outcomes` - Market outcome options
- `positions` - Trading positions
- `orders` - Order history
- `signals` - Trading signals
- `daily_snapshots` - Performance snapshots
- `withdrawals` - Withdrawal records
- `audit_logs` - System audit trail

### Agent Runner Architecture

```
AgentRunner
├── Model Resolver      # Picks provider with fallback chain
├── Prompt Builder      # Assembles system prompt
├── Session Loader      # Loads conversation history
├── Context Guard       # Compacts if approaching limits
├── Tool Registry       # Manages available tools
└── Agentic Loop        # LLM → Tool → Result → Repeat
```

**Key Features:**
1. **Rate Limit Handling**: Automatic detection and fallback to alternative providers
2. **Text Function Parser**: Handles Llama models that output `<function=...>` tags
3. **Tool Execution**: Async execution with error handling
4. **Session Persistence**: JSONL-based conversation storage

### Configuration

**Environment Variables (.env):**
```bash
# Application
APP_ENV=development
DEBUG=true
SECRET_KEY=your-secret-key

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/polymarket_bot
REDIS_URL=redis://localhost:6379/0

# LLM Providers
GROQ_API_KEY=your-groq-key           # Primary (fast inference)
OPENAI_API_KEY=your-openai-key       # Fallback
ANTHROPIC_API_KEY=your-anthropic-key # Fallback

# Polymarket
POLYMARKET_API_HOST=https://clob.polymarket.com

# Agent Settings
DEFAULT_LLM_PROVIDER=groq
DEFAULT_LLM_MODEL=llama-3.1-8b-instant
AGENT_MAX_TURNS=20
```

---

## Recent Fixes & Improvements

### Rate Limit Handling (2026-02-02)
- Added automatic provider fallback when rate limits are hit
- Detects 429 errors and "rate_limit" messages
- Switches to next available provider in chain
- Returns graceful error if all providers exhausted

### Text Function Parser (2026-02-02)
- Llama models sometimes output tool calls as text: `<function=name>{args}</function>`
- Added parser to extract and execute these text-based function calls
- Cleans response content by removing raw function tags
- Seamless handling regardless of how the model outputs tool calls

### Agent Creation Flow
- Added bot selector dropdown when creating agents
- Allows selecting from existing bots before agent creation
- Improved UX for the agent creation workflow

---

## Running the Project

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 6+

### Backend Setup
```bash
cd portymarket

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn src.main:app --host 0.0.0.0 --port 8888 --reload
```

### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev  # Runs on port 8889
```

### Quick Start (Both Services)
```bash
# Terminal 1 - Backend
source .venv/bin/activate && uvicorn src.main:app --host 0.0.0.0 --port 8888 --reload

# Terminal 2 - Frontend
cd frontend && npm run dev
```

---

## Known Issues & Limitations

1. **Groq Rate Limits**: Free tier has 100k tokens/day limit. System automatically falls back to other providers.

2. **Wallet Connect Warnings**: Some optional dependencies for MetaMask SDK show warnings but don't affect functionality.

3. **Mock Trading Mode**: When `py-clob-client` is not installed, the system runs in mock mode for order execution.

4. **Memory Token Estimation**: Uses rough estimation (4 chars per token) for context window management.

---

## Next Steps (Phase 5 Completion)

- [ ] Add more research tools (sentiment analysis, news aggregation)
- [ ] Implement scheduled agent runs (cron-based trading cycles)
- [ ] Add performance analytics charts
- [ ] WebSocket support for real-time updates
- [ ] Agent comparison dashboard
- [ ] Backtesting framework

---

## File Structure Reference

### Backend Key Files
```
src/
├── main.py                      # FastAPI application entry
├── config.py                    # Pydantic settings
├── agent/
│   ├── runner.py                # Agent execution engine
│   ├── scheduler.py             # Scheduled runs
│   ├── trade_cycle.py           # Trading cycle logic
│   ├── providers/
│   │   ├── base.py              # Base provider interface
│   │   ├── groq.py              # Groq (Llama) provider
│   │   ├── openai_provider.py   # OpenAI provider
│   │   ├── anthropic.py         # Anthropic provider
│   │   ├── ollama.py            # Local Ollama provider
│   │   └── factory.py           # Provider factory
│   ├── prompts/
│   │   ├── builder.py           # Dynamic prompt assembly
│   │   └── personalities.py     # Trading personalities
│   ├── memory/
│   │   └── manager.py           # Memory management
│   └── tools/
│       ├── registry.py          # Tool registration
│       ├── trading.py           # Trading tools
│       ├── research.py          # Research tools
│       └── memory.py            # Memory tools
├── api/
│   └── routes/
│       ├── bots.py
│       ├── agents.py
│       ├── markets.py
│       ├── positions.py
│       └── analytics.py
└── db/
    └── models/
        ├── bot.py
        ├── agent.py
        ├── market.py
        ├── position.py
        └── order.py
```

### Frontend Key Files
```
frontend/src/
├── app/
│   ├── layout.tsx               # Root layout
│   ├── page.tsx                 # Dashboard home
│   └── (dashboard)/
│       ├── bots/
│       ├── agents/
│       ├── markets/
│       ├── positions/
│       └── analytics/
├── components/
│   ├── ui/                      # Base components
│   ├── layout/                  # Header, sidebar
│   ├── bots/                    # Bot components
│   ├── agents/                  # Agent components
│   └── charts/                  # Chart components
└── lib/
    ├── api/                     # API client modules
    ├── stores/                  # Zustand stores
    └── hooks/                   # Custom hooks
```

---

## Contact & Support

For issues or questions, please open a GitHub issue or contact the development team.

---

*Last updated: 2026-02-02*
