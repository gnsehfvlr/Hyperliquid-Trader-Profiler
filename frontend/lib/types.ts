export type Value = string | number | null;
export interface Trade {
  id: string;
  coin: string;
  dex: string;
  direction: string;
  entry_time: number | null;
  observed_start: number;
  exit_time: number | null;
  entry_price: Value;
  exit_price: Value;
  max_size: Value;
  duration_ms: Value;
  gross_pnl: Value;
  fees: Value;
  funding: Value;
  net_pnl: Value;
  complete: boolean;
  eligible: boolean;
  status: string;
  reasons: string[];
  fill_ids: number[];
}
export interface Fact {
  id: string;
  title: string;
  text: string;
  kind: string;
  evidence: Record<string, unknown>;
}
export interface Analysis {
  wallet: string;
  updated: number;
  period: { start: number; end: number };
  metrics: Record<string, Value>;
  coverage: {
    first_fill: number | null;
    last_fill: number | null;
    collected_fills: number;
    selected_fills: number;
    eligible_trades: number;
    incomplete_trades: number;
    invalid_fills: number;
    source: string;
    confidence: string;
    endpoint_status: Record<string, string>;
  };
  styles: string[];
  warnings: string[];
  scores: {
    name: string;
    value: Value;
    formula: string;
    weight: number;
    minimum_data: string;
    metrics: string[];
    confidence: string;
  }[];
  behaviors: Fact[];
  trades: Trade[];
  fills: Record<string, unknown>[];
  positions: Record<string, unknown>[];
  equity: { time: number; value: Value }[];
  pnl_series: {time:number;value:Value}[];
  daily: {
    date: string;
    net: Value;
    cumulative: Value;
    drawdown: Value;
    volume: Value;
    fees: Value;
    funding: Value;
    fills: number;
  }[];
  assets: {
    coin: string;
    volume: Value;
    net: Value;
    share: Value;
    fees: Value;
    funding: Value;
    fills: number;
  }[];
  activity: number[][];
  streaks: { id: string; time: number; net: Value; outcome: string }[];
  spot: { balances?: Record<string, unknown>[] };
  orders: Record<string, unknown>[];
  ledger: Record<string, unknown>[];
}
export interface Insights {
  mode: string;
  assessment: string;
  findings: Fact[];
  notice: string;
}
