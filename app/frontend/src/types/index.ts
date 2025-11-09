/**
 * TypeScript type definitions for ROMA-01 Trading Platform
 */

export interface Agent {
  id: string;
  name: string;
  is_running: boolean;
  cycle_count: number;
  runtime_minutes: number;
}

export interface AgentStatus {
  agent_id: string;
  name: string;
  is_running: boolean;
  cycle_count: number;
  runtime_minutes: number;
}

export interface Account {
  total_wallet_balance: number;
  available_balance: number;
  total_unrealized_profit: number;
}

export interface Position {
  symbol: string;
  side: "long" | "short";
  position_amt: number;
  entry_price: number;
  mark_price: number;
  unrealized_profit: number;
  leverage: number;
  liquidation_price: number;
}

export interface Performance {
  total_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  avg_profit: number;
  avg_loss: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown: number;
  total_pnl: number;
  best_trade?: {
    symbol: string;
    pnl: number;
  };
  worst_trade?: {
    symbol: string;
    pnl: number;
  };
}

export interface Decision {
  timestamp: string;
  cycle_number: number;
  chain_of_thought: string;
  decisions: Array<{
    action: string;
    symbol?: string;
    leverage?: number;
    position_size_usd?: number;
    stop_loss?: number;
    take_profit?: number;
    reasoning: string;
  }>;
  account_state: Account;
  positions: Position[];
}

export interface EquityPoint {
  timestamp: string;
  cycle: number;
  equity: number;
  pnl: number;
}

export interface Trade {
  symbol: string;
  side: "long" | "short";
  entry_price: number;
  close_price: number;
  quantity: number;
  leverage: number;
  open_time: string;
  close_time: string;
  pnl_pct: number;
  pnl_usdt: number;
  commission?: number;
}

export interface TechnicalIndicator {
  symbol: string;
  timeframe: string;
  timestamp: string;
  price: number;
  rsi?: number;
  macd?: number;
  macd_signal?: number;
  macd_histogram?: number;
  ema_20?: number;
  ema_50?: number;
  ema_200?: number;
  atr?: number;
  volume?: number;
  signal?: string;
  signal_strength?: number;
  trend?: string;
  support_level?: number;
  resistance_level?: number;
}

export interface TechnicalSignal {
  symbol: string;
  timeframe: string;
  signal_type: "buy" | "sell" | "neutral" | "strong_buy" | "strong_sell";
  confidence: number;
  indicators: {
    rsi?: number;
    macd?: number;
    ema_cross?: string;
    volume_spike?: boolean;
  };
  reasoning: string;
  timestamp: string;
}

export interface Analytics {
  total_trades: number;
  win_rate: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown: number;
  avg_holding_time: number;
  best_symbol?: string;
  worst_symbol?: string;
  daily_performance?: Array<{
    date: string;
    pnl: number;
    trades: number;
  }>;
}

export interface Prompt {
  id: string;
  name: string;
  content: string;
  description?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PromptSet {
  core_rules: string;
  custom_prompts: Prompt[];
}

export interface FullPromptPreview {
  full_prompt: string;
}

