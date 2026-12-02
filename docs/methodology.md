# Methodology

Version 1.0. Financial accounting uses Python `Decimal` from exchange strings. JSON financial values remain strings. JavaScript numbers are used only for display and chart coordinates. USD labels refer to USDC-denominated perpetual accounting; no USDC/USD conversion is applied.

## Populations, not interchangeable totals

1. **Selected executions:** valid perpetual fills whose timestamps are inside inclusive UTC `[start, end]`. Fill count includes spot executions; perp and spot counts are separately exposed. Perpetual volume and PnL exclude spot.
2. **Observed lifecycles:** reconstructed market positions intersecting the period. A lifecycle can include events outside the range. Details show its whole observed lifecycle.
3. **Eligible trades:** complete, closed lifecycles with both entry and exit inside the requested period. Win rate, expectancy, outcome ratios, holding times, and streaks use this population only.
4. **Current snapshots:** base-DEX account value, queried-DEX open positions, spot balances and leverage. These are current, never backdated by the period selector.

A wallet's selected-fill net PnL is not the sum of eligible trade net PnLs: boundary positions, open positions, incomplete positions and unallocated funding are deliberately excluded from the latter. Dashboard labels distinguish the populations.

## Execution normalization and reconstruction

- Exact `coin` is the market key. `BTC` and `xyz:BTC` are different markets.
- `@index` markets, slash pairs, and `Buy`/`Sell` spot directions are retained as raw executions but excluded from perpetual PnL. Spot balances are not converted to historical capital.
- Deduplicate fills by `(coin, tid)`, not order ID: one order may have many fills.
- Sort by timestamp **stably**, preserving the API order within equal timestamps. Trade IDs are not sequential timestamps. A discontinuous `startPosition` invalidates continuity rather than inventing intermediate trades.
- Signed quantity is positive for `B` and negative for `A`. The closing leg is `min(abs(startPosition), fillSize)` when the signs oppose; the rest is an opening leg.
- A flat-to-position transition creates a lifecycle. Scaling in and partial exits stay in it. Reaching zero closes it. A flip closes one and opens another. Fee allocation is proportional to closing/opening quantity.
- Average entry is the quantity-weighted average of observed entry executions; average exit is quantity-weighted exits. The independent cost basis uses *remaining* inventory after partial exits.
- Maximum size is peak absolute units. Entry/exit times and holding duration are exact observed timestamps. Open duration is not reported as closed holding time.
- A nonzero initial position creates an incomplete boundary lifecycle with unknown entry price/time. Discontinuities, known collection gaps, non-USDC nonzero fees, ambiguous funding, or failed PnL reconciliation invalidate eligibility. Zero fees in an unspecified currency add no monetary uncertainty.
- Gross realized PnL is exchange `closedPnl`. For complete positions, independently check `(exitPrice − remainingAverageCost) × closedSize × directionSign`. Tolerance: max(0.02 USDC, 0.01% of absolute fill PnL). A mismatch retains reported gross PnL but withholds lifecycle net PnL.
- `fee` already includes `builderFee`; do **not** add builder fee a second time. Negative fees are rebates.
- Funding `delta.usdc` is signed cash received: positive credit, negative payment. Do not add `cumFunding` from current positions again.
- Funding is assigned to exactly one compatible lifecycle. A funding timestamp shared by a flip is ambiguous. Historical records with `nSamples > 1` are conservatively not assigned to individual lifecycles; all observed lifecycles in that market are marked funding-incomplete. This may withhold more trades than necessary. `nSamples: null` is treated as a single posted record. Wallet totals retain observed posted funding even when lifecycle allocation is unknown.

## Formulas

Let `x_i` be eligible trade net PnL, `W={x_i>0}`, `L={x_i<0}`, `N` eligible trades. Break-even trades are included in N.

| Metric | Definition / minimum |
|---|---|
| Gross realized PnL | Sum selected perp fill `closedPnl` |
| Trading fees | Sum selected USDC perp `fee`; N/A for nonzero unconverted fees |
| Funding | Sum selected reported funding cash entries; N/A if collection unavailable/partial |
| Observed net PnL | Gross − fees + funding; N/A if invalid fills, unknown fee conversion or incomplete funding collection |
| Unrealized PnL | Sum returned current positions; not added to historical realized net |
| Notional volume | Sum `price × abs(size)` across selected perpetual fills, both sides |
| Win rate | `100 × count(W) / N`; N≥1 |
| Average win/loss | Arithmetic mean in W/L, preserving the negative loss sign |
| Profit factor | `sum(W) / abs(sum(L))`; nonzero losses required (not infinity when no losses) |
| Payoff ratio | `mean(W) / abs(mean(L))`; both groups required |
| Expected value | `sum(x_i) / N`; N≥1 |
| Best/worst trade | Maximum/minimum x_i, including a loss as best when all trades lose |
| Holding time | Mean/median `(exit-entry)` in milliseconds across eligible trades |
| Long/short ratio | Number of eligible long lifecycles / short lifecycles; N/A without shorts |
| Consecutive wins/losses | Longest sign streak ordered by exit timestamp; break-even resets both |
| Daily/weekly/monthly PnL | UTC posted-event PnL buckets; Monday starts a week; not percentage returns |
| Realized-PnL drawdown | Maximum running peak minus cumulative daily observed net, starting at zero; USD, not account equity drawdown |
| Recovery factor | Observed net / nonzero realized-PnL drawdown |
| Trading consistency | Percent of observed **active PnL days** with positive net; not calendar-day return consistency |
| PnL volatility | Sample standard deviation of active-day net PnL; ≥2 days; USD, not return volatility |
| Concentration (HHI) | `sum((asset observed volume / total volume)^2)` |
| Asset share | Percentage of observed volume; not capital allocation |
| Peak entry notional | Peak units × lifecycle average entry price; descriptive sizing proxy, not historical capital at risk |

All zero denominators and absent samples yield null / **N/A**. Valid observed zero sums remain zero. The event PnL curve accumulates real fill/funding cash entries and displays up to approximately 600 chronological samples (including the last); no generated interpolation is used. Daily drawdown is sampled daily and can miss intraday extremes.

## Cash flows and returns

Portfolio `accountValueHistory` is plotted as exchange account equity. It can contain deposits, withdrawals, spot holdings, vault activity, and changing scope. Non-funding ledger entries are exposed independently. We do not infer return from equity differences, subtract an assumed deposit, or equate leaderboard all-time PnL to a bounded execution sample.

**Percentage returns, Sharpe, Sortino, Calmar and capital efficiency are withheld** until interval-level cash flows, account scope and capital denominators can be reconciled. This is intentional absence, not a zero score. A full time-weighted return engine and independently verified archive/indexer are not shipped in v1.0.

## Behavioral evidence

- Holding style, ≥5 eligible lifecycles: median under 5 minutes = Scalper; under 1 day = Day Trader; under 7 days = Swing Trader; otherwise Position Trader.
- Concentration style, ≥20 perpetual fills: HHI >0.5 = Concentrated Trader, otherwise Multi-asset Trader.
- Directional style, ≥10 eligible lifecycles: ≥80% long or ≥80% short.
- Loss-side additions: observed adding execution price is below known average cost for a long / above for a short. This is a mark-to-cost observation, not proof of emotional averaging down.
- Post-loss size escalation: adjacent entry-ordered eligible lifecycles, previous one already closed at next entry, previous net negative, subsequent peak entry notional >1.5× previous. Compare across markets cautiously. This does not establish revenge trading.
- Holding asymmetry reports winning and losing mean durations. Fees/gross ratio is reported only when gross realized PnL is positive.
- Liquidation counts require explicit fill metadata. Trigger orders require `isTrigger`; an ordinary losing exit is not a stop-loss order. Historical orders are capped upstream.
- Trend following, mean reversion, high-frequency strategy identity, repeated historical leverage, FOMO and overconfidence are **not classified** without sufficient evidence. Current leverage is shown only as current.

## Heuristic scores

No overall score is fabricated from missing dimensions. All individual scores are within 0–100 and have weight 1 (no composite aggregation). The radar requires at least three non-null dimensions.

| Dimension | Formula | Minimum | Inputs / confidence |
|---|---|---|---|
| Profitability | Win rate | 20 eligible complete closed trades | Observed sample only; not expected return or profitability guarantee |
| Diversification | `100 × (1 − HHI)` | 100 observed perp fills | Volume-based, strategy-dependent; not necessarily a virtue |
| Consistency | Positive active PnL days / active PnL days ×100 | 30 active days | Dependent on bounded observed window |
| Risk management | N/A | Verified historical capital and risk budgets | Not available |
| Capital efficiency | N/A | Reconciled capital series | Not available |
| Trading discipline | N/A | Known trading rules and intent | Unobservable from executions |
| Risk-adjusted performance | N/A | Validated return series | Not available |

## AI boundary

The optional OpenAI-compatible provider receives only calculated behavioral evidence and eligible sample size (no wallet private key, signatures, or raw freeform wallet annotations). It selects known evidence IDs and an assessment enum. Pydantic validates the schema and IDs; explanations are rendered from engine facts, so model-written monetary claims cannot enter the UI. No key, request failure or invalid output produces the deterministic brief. This is AI prioritization, not open-ended financial advice. Live model-provider operation is not verified without a supplied API key.
