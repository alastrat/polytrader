# PolyTrader Workflows

This document describes the main user workflows in the PolyTrader dashboard.

## Overview

PolyTrader is an AI-powered trading dashboard for Polymarket prediction markets. It allows you to create automated trading bots that execute strategies based on market signals.

## Prerequisites

- Backend API running at `http://localhost:8888`
- Frontend running at `http://localhost:8889` (or 3000)
- Database initialized
- (For live trading) Funded wallet with USDC on Polygon

---

## 1. Bot Management

Bots are the core trading entities that hold capital and execute strategies.

### Create a Bot

1. Navigate to `/bots`
2. Click "Create Bot"
3. Fill in the form:
   - **Name**: Descriptive name (e.g., "Main Trading Bot")
   - **Initial Capital**: Amount in USDC to allocate
   - **Wallet Address**: Your Polygon wallet (0x...)
   - **Mode**: `paper` (simulated) or `live` (real money)
   - **Max Drawdown %**: Stop trading if losses exceed this (default: 20%)
   - **Profit Withdrawal %**: Auto-withdraw this % of profits (default: 50%)
4. Click "Create Bot"

### Bot Controls

| Action | Description |
|--------|-------------|
| **Start** | Begin executing strategies and placing trades |
| **Stop** | Halt all trading activity |
| **Pause** | Stop new trades but keep monitoring positions |

### Bot States

- **Inactive**: Not trading, safe to modify
- **Active**: Actively trading based on strategies
- **Paused**: Monitoring only, no new trades

---

## 2. Strategy Management

Strategies define the trading logic for your bots.

### Available Strategy Types

| Type | Description | Key Parameters |
|------|-------------|----------------|
| **Momentum** | Trades based on price momentum | `lookback_period`, `momentum_threshold`, `volume_multiplier` |
| **Mean Reversion** | Bets on price returning to average | `lookback_period`, `std_deviation`, `mean_window` |
| **Sentiment** | Uses news/social sentiment | `sentiment_source`, `sentiment_threshold`, `news_impact_weight` |

### Create a Strategy

1. Navigate to `/strategies`
2. Click "Create Strategy"
3. Select a bot to attach the strategy to
4. Fill in the form:
   - **Name**: Strategy identifier
   - **Type**: Select from available types
   - **Parameters**: Configure type-specific settings
   - **Allocation %**: Capital allocation (1-100%)
5. Click "Create Strategy"

### Allocation Rules

- Total allocation across all active strategies cannot exceed 100%
- Higher allocation = more capital per trade
- Diversify with multiple strategies at lower allocations

---

## 3. Market Browser

Browse and analyze Polymarket prediction markets.

### Sync Markets

1. Navigate to `/markets`
2. Click "Sync Markets" to fetch latest from Polymarket
3. Markets are cached and updated periodically

### Market Information

- **Question**: The prediction being traded
- **Outcomes**: Yes/No or multiple choice options
- **Prices**: Current probability prices (0.00 - 1.00)
- **Volume**: 24h trading volume
- **Liquidity**: Available orderbook depth

### Orderbook

View the order book for any market:
- **Bids**: Buy orders (green)
- **Asks**: Sell orders (red)
- **Spread**: Difference between best bid/ask

---

## 4. Position Tracking

Monitor your open and closed positions.

### Open Positions (`/positions`)

- Real-time P&L updates (refreshes every 10 seconds)
- Shows: Market, Side, Quantity, Entry Price, Current Price, Unrealized P&L
- **Close Position**: Manually exit at market price

### Closed Positions (`/positions/closed`)

- Historical record of all completed trades
- Shows: Entry/Exit prices, Realized P&L, Close reason
- Filter by profitable/losing trades

### Orders (`/positions/orders`)

- View all order history
- Filter by status: Open, Filled, Cancelled, Failed
- Cancel pending orders

---

## 5. Analytics

Track your trading performance.

### Performance Metrics (`/analytics`)

| Metric | Description |
|--------|-------------|
| **Total P&L** | Overall profit/loss in USDC |
| **Total Return** | Percentage return on capital |
| **Win Rate** | Percentage of profitable trades |
| **Sharpe Ratio** | Risk-adjusted return measure |
| **Max Drawdown** | Largest peak-to-trough decline |
| **Profit Factor** | Gross profit / Gross loss |

### Equity Curve

Visual chart showing portfolio value over time.

### Trade History (`/analytics/trades`)

Detailed log of all trades with:
- Entry/exit prices and times
- P&L per trade
- Trade duration
- Close reason (take profit, stop loss, manual)

### Withdrawals (`/analytics/withdrawals`)

- View withdrawal history
- Request new withdrawal (up to 50% of profits)
- Track withdrawal status (pending, processing, completed)

---

## 6. Complete Trading Workflow

### Step 1: Setup

```
1. Ensure backend is running (localhost:8888)
2. Open dashboard (localhost:8889)
3. Connect wallet (optional, for live trading)
```

### Step 2: Create Bot

```
Navigate: /bots → Create Bot
- Name: "My First Bot"
- Capital: 1000 USDC
- Mode: paper (start with paper trading!)
- Max Drawdown: 20%
```

### Step 3: Add Strategies

```
Navigate: /strategies → Create Strategy
- Select your bot
- Type: momentum
- Allocation: 50%
- Configure parameters

Repeat to add more strategies (e.g., mean_reversion at 30%)
```

### Step 4: Sync Markets

```
Navigate: /markets → Sync Markets
- Wait for markets to load
- Browse available markets
```

### Step 5: Start Trading

```
Navigate: /bots → Your Bot → Start
- Bot begins analyzing markets
- Strategies generate signals
- Orders are placed automatically
```

### Step 6: Monitor

```
- /positions: Watch open positions
- /analytics: Track performance
- Adjust strategies as needed
```

### Step 7: Withdraw Profits

```
Navigate: /analytics/withdrawals
- View available profit
- Request withdrawal
- Funds sent to your wallet
```

---

## Risk Management

### Built-in Protections

1. **Max Drawdown**: Bot stops if losses exceed threshold
2. **Position Sizing**: Based on strategy allocation
3. **Paper Trading**: Test strategies without real money

### Best Practices

- Start with paper trading mode
- Use multiple uncorrelated strategies
- Set conservative max drawdown (10-20%)
- Monitor regularly, especially initially
- Don't allocate 100% - keep reserves

---

## Troubleshooting

### Bot Won't Start

- Check if bot has at least one active strategy
- Verify wallet has sufficient balance (live mode)
- Check backend logs for errors

### Strategy Creation Fails

- Ensure bot exists and is selected
- Verify total allocation ≤ 100%
- Check parameter values are valid

### No Trades Executing

- Verify bot is in "Active" state
- Check if strategies are generating signals
- Review market conditions (low volume markets may not trigger)

### API Connection Issues

- Verify backend is running on port 8888
- Check browser console for CORS errors
- Ensure `.env.local` has correct API URL
