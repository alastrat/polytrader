// Bot types
export interface Bot {
  id: string;
  name: string;
  initial_capital: string;
  current_capital: string;
  mode: 'paper' | 'live';
  is_active: boolean;
  max_drawdown_pct?: string;
  profit_withdrawal_pct?: string;
  pnl: string;
  pnl_pct: string;
  created_at?: string;
  updated_at?: string;
  strategies?: Strategy[];
  positions?: Position[];
}

export interface BotCreateInput {
  name: string;
  initial_capital: number;
  wallet_address: string;
  mode: 'paper' | 'live';
  max_drawdown_pct?: number;
  profit_withdrawal_pct?: number;
}

export interface BotUpdateInput {
  name?: string;
  mode?: 'paper' | 'live';
  max_drawdown_pct?: number;
  profit_withdrawal_pct?: number;
  is_active?: boolean;
}

// Strategy types
export type StrategyType = 'momentum' | 'mean_reversion' | 'sentiment' | 'arbitrage';

export interface Strategy {
  id: string;
  bot_id: string;
  name: string;
  type: StrategyType;
  parameters: Record<string, unknown>;
  allocation_pct: string;
  is_active: boolean;
  performance_score: string;
  created_at?: string;
  updated_at?: string;
}

export interface StrategyCreateInput {
  name: string;
  type: StrategyType;
  parameters: Record<string, unknown>;
  allocation_pct: number;
  is_active?: boolean;
}

export interface StrategyUpdateInput {
  name?: string;
  parameters?: Record<string, unknown>;
  allocation_pct?: number;
  is_active?: boolean;
}

// Strategy parameter definitions by type
export interface MomentumParams {
  lookback_period: number;
  momentum_threshold: number;
  volume_multiplier: number;
}

export interface MeanReversionParams {
  lookback_period: number;
  std_deviation: number;
  mean_window: number;
}

export interface SentimentParams {
  sentiment_source: string;
  sentiment_threshold: number;
  news_impact_weight: number;
}

export interface ArbitrageParams {
  min_spread: number;
  max_exposure: number;
  slippage_tolerance: number;
}

// Market types
export interface Market {
  id: string;
  question: string;
  description?: string;
  end_date?: string;
  category?: string;
  tags?: string[];
  volume_24h?: string;
  liquidity?: string;
  outcomes: MarketOutcome[];
  created_at?: string;
  updated_at?: string;
}

export interface MarketOutcome {
  id: string;
  market_id: string;
  name: string;
  current_price?: string;
}

export interface OrderbookLevel {
  price: string;
  size: string;
}

export interface Orderbook {
  bids: OrderbookLevel[];
  asks: OrderbookLevel[];
  timestamp: string;
}

// Position types
export type PositionStatus = 'open' | 'closed' | 'liquidated';
export type PositionSide = 'buy' | 'sell';

export interface Position {
  id: string;
  bot_id: string;
  strategy_id?: string;
  market_id: string;
  outcome_id: string;
  side: PositionSide;
  quantity: string;
  avg_entry_price: string;
  current_price?: string;
  unrealized_pnl?: string;
  status: PositionStatus;
  closed_at?: string;
  close_reason?: string;
  created_at?: string;
  updated_at?: string;
  market?: Market;
  outcome?: MarketOutcome;
}

// Order types
export type OrderType = 'market' | 'limit';
export type OrderSide = 'buy' | 'sell';
export type OrderStatus = 'pending' | 'open' | 'filled' | 'partial' | 'cancelled' | 'failed';

export interface Order {
  id: string;
  bot_id: string;
  strategy_id?: string;
  position_id?: string;
  market_id: string;
  outcome_id: string;
  polymarket_order_id?: string;
  type: OrderType;
  side: OrderSide;
  quantity: string;
  price?: string;
  filled_quantity: string;
  avg_fill_price?: string;
  status: OrderStatus;
  tx_hash?: string;
  error_message?: string;
  created_at?: string;
  updated_at?: string;
}

// Analytics types
export interface PerformanceMetrics {
  bot_id: string;
  name: string;
  initial_capital: string;
  current_capital: string;
  total_pnl: string;
  total_return_pct: string;
  mode: string;
  is_active: boolean;
  all_time_stats?: AllTimeStats;
}

export interface AllTimeStats {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_profit: string;
  total_loss: string;
  avg_win: string;
  avg_loss: string;
  profit_factor?: number;
  sharpe_ratio?: number;
  max_drawdown?: string;
}

export interface DailyPnL {
  bot_id: string;
  date: string;
  starting_capital?: string;
  ending_capital?: string;
  total_pnl: string;
  realized_pnl: string;
  unrealized_pnl: string;
  num_trades: number;
  win_rate?: string;
}

export interface DailySnapshot {
  date: string;
  starting_capital?: string;
  ending_capital?: string;
  total_pnl: string;
  realized_pnl: string;
  unrealized_pnl: string;
  num_trades: number;
  win_rate?: string;
}

export interface Trade {
  id: string;
  market_id: string;
  outcome_id: string;
  side: string;
  quantity: string;
  entry_price: string;
  exit_price?: string;
  pnl: string;
  pnl_pct: string;
  close_reason?: string;
  opened_at: string;
  closed_at?: string;
}

// Withdrawal types
export type WithdrawalStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface Withdrawal {
  id: string;
  bot_id: string;
  amount: string;
  destination_address: string;
  status: WithdrawalStatus;
  tx_hash?: string;
  requested_at: string;
  completed_at?: string;
}

export interface WithdrawalCalculation {
  status: 'calculated' | 'skipped';
  withdrawable?: string;
  current_capital?: string;
  capital_after_withdrawal?: string;
  reason?: string;
}

// Signal types
export type SignalType = 'entry' | 'exit';
export type SignalAction = 'buy' | 'sell';

export interface Signal {
  id: string;
  bot_id: string;
  strategy_id: string;
  market_id: string;
  outcome_id: string;
  signal_type: SignalType;
  action: SignalAction;
  confidence: string;
  target_price?: string;
  reason?: string;
  acted_on: boolean;
  created_at: string;
}

// Activity types
export interface Activity {
  id: string;
  type: 'trade' | 'signal' | 'bot_start' | 'bot_stop' | 'withdrawal' | 'error';
  title: string;
  description?: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}

// API Response types
export interface ApiResponse<T> {
  data?: T;
  message?: string;
  error?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

// User types
export interface User {
  id: string;
  wallet_address: string;
  email?: string;
  created_at: string;
}

// Dashboard types
export interface DashboardStats {
  total_bots: number;
  active_bots: number;
  total_capital: string;
  total_pnl: string;
  total_pnl_pct: string;
  open_positions: number;
  win_rate?: number;
}

// Agent types
export type AgentPersonality = 'superforecaster' | 'aggressive' | 'conservative' | 'contrarian';

export interface Agent {
  id: string;
  bot_id: string;
  name: string;
  llm_provider: string;
  llm_model: string;
  personality: AgentPersonality;
  custom_instructions?: string;
  is_active: boolean;
  current_session_id?: string;
  created_at: string;
  updated_at: string;
}

export interface AgentCreateInput {
  name: string;
  llm_provider?: string;
  llm_model?: string;
  personality?: AgentPersonality;
  custom_instructions?: string;
}

export interface AgentUpdateInput {
  name?: string;
  llm_provider?: string;
  llm_model?: string;
  personality?: AgentPersonality;
  custom_instructions?: string;
  is_active?: boolean;
}

export interface AgentMessage {
  content: string;
  session_id?: string;
}

export interface AgentMessageResponse {
  response: string;
  session_id: string;
  turns_used?: number;
}

export interface TradeCycleResponse {
  response: string;
  session_id: string;
  trades_executed: number;
  markets_analyzed: number;
  passed: boolean;
  duration_seconds: number;
}

export interface AgentMemory {
  files: Record<string, string>;
  total_files: number;
}

export interface SessionSummary {
  session_id: string;
  turns: number;
  tool_calls: number;
  started_at?: string;
  last_activity?: string;
}

export interface SessionTurn {
  timestamp: string;
  user_message: string;
  tool_calls: ToolCallRecord[];
  tool_results: unknown[];
  assistant_response: string;
}

export interface ToolCallRecord {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
}

export interface SchedulerConfig {
  trade_interval_hours: number;
  review_interval_hours: number;
  run_immediately: boolean;
}

export interface SchedulerStatus {
  agent_id: string;
  bot_id: string;
  personality: string;
  trade_interval: number;
  review_interval: number;
  started_at?: string;
  last_trade_cycle?: string;
  last_review?: string;
  next_trade_cycle?: string;
  next_review?: string;
  cycles_completed: number;
}

export interface AgentStatus {
  agent_id: string;
  is_active: boolean;
  current_session?: string;
  queue_length: number;
  active_task: boolean;
  has_session: boolean;
}
