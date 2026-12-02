<p align="center"><img src="docs/banner.svg" alt="Hyperliquid Trader Profiler — Understand the trader. Beyond the trades." width="100%" /></p>

<p align="center">
  <a href="https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler/actions/workflows/ci.yml"><img src="https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-61dfbd" alt="MIT license" /></a>
  <img src="https://img.shields.io/badge/Next.js-16-111820" alt="Next.js 16" />
  <img src="https://img.shields.io/badge/Python-3.14-3776AB" alt="Python 3.14" />
  <img src="https://img.shields.io/badge/network-Hyperliquid_Mainnet-61dfbd" alt="Hyperliquid Mainnet" />
</p>

# Hyperliquid Trader Profiler

**Understand the trader. Beyond the trades.**

A self-hostable, open-source Hyperliquid research platform for performance analytics, behavioral profiling, risk observations and evidence-grounded intelligence. Paste a public wallet address to inspect its execution history, reconstructed position lifecycles, trading habits and data limitations.

**Real data. Explicit uncertainty. No wallet connection or trading permissions.** The core service needs no AI API key. This is a bounded-history research release, not a complete lifetime trading record or an audited predictor of trader skill.

[Quick start](#quick-start) · [Dashboard](#the-research-workspace) · [Methodology](docs/methodology.md) · [Validation](docs/validation.md) · [API](docs/api.md) · [Contributing](CONTRIBUTING.md)

## Why this exists

A fill is not a trade. A deposit is not profit. A missing history window is not a zero return. Wallet dashboards become misleading when those distinctions disappear.

Trader Profiler separates selected-execution accounting from complete position statistics. It identifies observable patterns—concentration, holding-time asymmetry, additions while underwater, position-size increases after losses—and makes the supporting metrics inspectable. When the data cannot establish a conclusion, the interface says so.

## Actual interface

These screenshots were captured by Playwright against the running Next.js/FastAPI application using real cached Mainnet responses. They are not design mockups or synthetic test fixtures. Public-wallet values are time-specific observations, not endorsements.

### Landing

![Landing page](docs/screenshots/landing.png)

### Trader overview

![Actual trader overview](docs/screenshots/overview.png)

<details>
<summary>Performance, risk, behavior, trades, insights and reports</summary>

**Performance analytics**

![Performance](docs/screenshots/performance.png)

**Risk analysis**

![Risk](docs/screenshots/risk.png)

**Behavioral evidence**

![Behavior](docs/screenshots/behavior.png)

**Position lifecycle history**

![Trade history](docs/screenshots/trades.png)

**Evidence-based intelligence**

![Intelligence brief](docs/screenshots/insights.png)

**Downloadable reports**

![Report preview](docs/screenshots/reports.png)

[Mobile screenshot](docs/screenshots/mobile.png)

</details>

No public hosted demo is claimed. Run it locally at **http://localhost:3000**.

## Key capabilities

- **Mainnet data:** fills, funding, current margin/positions, spot balances, sampled equity, historical orders and non-funding ledger entries. No runtime mock-data fallback.
- **Position reconstruction:** long/short, scaling, partial exits, flips, multiple fills per order, explicit liquidation metadata, fee allocation and market/DEX isolation.
- **Performance:** observed realized/net/unrealized PnL, notional volume, complete-trade win rate, payoff/profit factors, expectancy, holding times, streaks, USD realized-PnL drawdown and asset concentration.
- **Behavior:** style heuristics, concentration, winning/losing duration comparison, observed loss-side additions, post-loss sizing evidence and trigger-order observations. Possible interpretations are distinguished from observations.
- **Transparent scores:** formulas, sample thresholds and confidence. Missing dimensions remain N/A; no invented overall score.
- **Research workflow:** inclusive UTC ranges, raw fills separate from trades, asset/direction filters, sorting, lifecycle detail, CSV and same-period wallet comparison.
- **Intelligence:** deterministic evidence brief, optionally prioritized through an OpenAI-compatible provider. Financial calculations remain in the engine.
- **Portable reports:** standalone HTML, PDF with static PnL chart, full JSON, lifecycle CSV and fill CSV.

## The research workspace

| View | What you can inspect |
|---|---|
| Overview | Observed net PnL, complete-trade ratios, event PnL curve, evidence-gated profile, current snapshots |
| Performance | Sampled equity, realized-PnL drawdown, daily/weekly/monthly PnL, outcome/holding charts, performance calendar |
| Trade History | Searchable/sortable lifecycle table, raw executions, entry/exit details, completeness, CSV |
| Positions | Current queried-DEX positions/leverage, spot balances, historical orders and capital movements |
| Risk Analysis | Largest eligible loss, streaks, concentration, fee/funding cost and liquidation evidence |
| Behavior Analysis | Holding styles, UTC activity heatmap, sizing and holding evidence, lifecycle timeline |
| Asset Analysis | Volume distribution and market-specific observed net PnL |
| AI Insights | Verified evidence, optional AI prioritization, safe no-key/error fallback |
| Reports | HTML/PDF/JSON/CSV downloads with coverage and methodology |
| Methodology | Populations, calculations, scoring formulas and collection health |
| Compare | Two wallets, identical requested period and metrics, visible coverage differences |

24H, 7D, 30D, 90D, All Available and custom UTC ranges recalculate the selected data and statistical cohort. Current positions and balances are explicitly labeled as live snapshots, not historical reconstructions. “All Available” never means verified lifetime history.

## Accounting principles

```text
Observed perpetual net PnL = Σ closedPnl − Σ inclusive USDC fee + Σ signed funding received
Trade net PnL             = lifecycle gross − allocated fees + attributable funding
Win rate                  = winning eligible lifecycles / all eligible lifecycles
Eligible lifecycle        = complete + closed + entry and exit inside selected period
```

Fees already include builder fees. Funding is not added twice from current-position cumulative fields. Spot token fees are never assumed to be USD. Boundary positions and ambiguous funding cannot silently enter win-rate statistics.

Account equity includes cash flows. **Cash-flow-adjusted percentage returns, Sharpe, Sortino, Calmar and capital efficiency are intentionally withheld.** Full definitions, precision choices, score formulas and limitations are in [methodology](docs/methodology.md).

## Architecture

```mermaid
flowchart LR
    Browser[Next.js dashboard] --> Proxy[Same-origin API proxy]
    Proxy --> API[FastAPI + Pydantic]
    API --> Collector[Read-only Mainnet collector]
    Collector --> Hyperliquid[Hyperliquid info API]
    API <--> DB[(SQLite raw snapshots / analyses)]
    API --> Engine[Decimal lifecycle + analytics engine]
    Engine --> Evidence[Behavior + scoring evidence]
    Evidence --> AI[Optional AI evidence selector]
    Engine --> Export[HTML / PDF / JSON / CSV]
    Engine --> Charts[ECharts visualizations]
```

```mermaid
flowchart LR
    Fills[Executions + funding] --> Normalize[Validate / deduplicate]
    Normalize --> Reconstruct[Reconstruct position lifecycles]
    Reconstruct --> Gate[Completeness + period gate]
    Gate --> Metrics[Performance and behavioral evidence]
    Metrics --> Output[Dashboard and reports]
    Gate --> Limits[Visible limitations / N/A]
    Limits --> Output
```

See [architecture and deployment](docs/architecture.md) for operational limits and module boundaries.

## Technology stack

| Layer | Technology |
|---|---|
| UI | Next.js 16, React 19, TypeScript 6, custom responsive CSS, Lucide |
| Visualization | Apache ECharts 6, SVG rendering, accessible labels and empty states |
| API / accounting | Python 3.14, FastAPI, Pydantic 2, HTTPX, Decimal |
| Reports / storage | ReportLab, escaped HTML, SQLite |
| Verification | Pytest/coverage, Ruff, Mypy, Vitest, Playwright, pip-audit, npm audit |
| Operations | Docker Compose, non-root containers, GitHub Actions |

Dependencies are pinned in lockfiles. Direct REST makes the collector auditable without importing order/signing functionality. Decimal avoids binary-float accounting drift; pandas/NumPy are not required for this bounded workload.

## Quick start

Prerequisites: Git and Docker with Compose v2+.

```bash
git clone https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler.git
cd Hyperliquid-Trader-Profiler
cp .env.example .env
docker compose up --build
```

Open **http://localhost:3000**. API docs: **http://localhost:8000/docs**.

Paste a Hyperliquid account address, or use the public leaderboard example. Initial collection can take up to three minutes for high-activity wallets. Results show their actual coverage and collection time. The cache defaults to five minutes; Refresh requests a new snapshot.

Detached startup and health check:

```bash
docker compose up --build -d --wait
curl http://localhost:8000/health
docker compose logs --tail=50
```

Stop with `docker compose down`. The data volume is preserved. Public hosting requires your own HTTPS ingress and deployment credentials; see [operations](docs/architecture.md#deployment).

## Manual installation

Python 3.14 and Node.js 24 LTS (or compatible newer Node) are required.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
cp .env.example .env
PYTHONPATH=backend uvicorn profiler.api:app --env-file .env --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

For the optimized build, use `npm run build` then `npm run start`. The standalone Docker output is launched with `node server.js` inside the image. Local Next may print its standalone-output advisory when using `next start`; the Docker path uses the standalone server directly.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `AI_API_KEY` | Empty | Optional server-only model credential |
| `AI_BASE_URL` | `https://api.openai.com/v1` | Operator-controlled OpenAI-compatible endpoint |
| `AI_MODEL` | `gpt-4.1-mini` | Provider model name; configurable |
| `CACHE_TTL_SECONDS` | `300` | Raw snapshot freshness |
| `DATABASE_PATH` | `.cache/profiler.sqlite` | Manual backend SQLite path; Compose uses `/data` |
| `CORS_ORIGINS` | `http://localhost:3000` | Explicit comma-separated origins |
| `BACKEND_URL` | `http://127.0.0.1:8000` | Server-side Next proxy target; Compose overrides internally |
| `WEB_PORT` / `API_PORT` | `3000` / `8000` | Compose loopback port mappings |

Never put AI keys in `NEXT_PUBLIC_*` variables or commit `.env`. No Hyperliquid credentials are needed.

## API usage

```bash
curl http://localhost:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"wallet":"0xf5d81a135f756ca16544e53c20fc20643ec3ad53","start":0}'
```

Use returned `period.start` / `period.end` when downloading the matching report:

```text
GET /api/report/{wallet}?format=pdf&start={start}&end={end}
POST /api/insights  {"wallet":"0x…","start":0,"end":…}
```

Financial values are decimal strings; unavailable values are JSON null. [API reference](docs/api.md) documents schemas, errors, limits and upstream endpoints.

## Testing

```bash
source .venv/bin/activate
ruff check backend scripts
mypy backend/profiler
pytest --cov=profiler --cov-report=term-missing
python scripts/check_secrets.py

cd frontend
npm ci
npm run lint
npm run typecheck
npm run test
npm run build
npx playwright install chromium
npm run e2e
```

Deterministic browser tests use clearly labeled **synthetic** fixtures under `tests/e2e/fixtures`. These are never imported by the runtime. They cover desktop/mobile analysis, charts, navigation, periods, search/details/CSV, comparison, intelligence and errors.

Live tests are separate, opt-in and dependent on exchange availability:

```bash
python scripts/validate_live.py
node scripts/capture-ui.mjs  # backend + production frontend must already be running
node scripts/live-browser.mjs  # opt-in real browser-to-Mainnet checks
```

The live script writes snapshots to ignored local artifacts and a reproducible summary to `docs/validation-live.json`. Screenshots and real report downloads are captured without browser route mocks. The CI workflow runs backend/frontend checks, deterministic browser tests, dependency audits and Docker startup. The separate Live Mainnet Validation workflow is manually triggered.

## Validation results

See [validation record](docs/validation.md), [Mainnet observations](docs/validation-live.json), and [UI run](docs/ui-validation.json). Counts and coverage are recorded from actual runs, not inferred from configured workflows. The badge above links to real GitHub Actions.

Validation checks fee/PnL conservation, duplicate-free execution identity, schema acceptance and independently recomputed raw-API arithmetic. It does **not** certify lifetime returns, validate every strategy category, or establish equivalence with a third-party analytics provider. Sampled high-activity, low-activity, profitable and losing observation windows are included; the empty-address check is independently observed.

## Sources and known limitations

- [Hyperliquid info API](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint), [rate limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits), [official SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk), and [public leaderboard](https://stats-data.hyperliquid.xyz/Mainnet/leaderboard).
- Bounded history: documented recent-fill limits, application page budgets, timestamp saturation and optional endpoint failures can omit history. Some observed responses exceed the documented 10,000-fill threshold; this is recorded, not treated as lifetime completeness. A latest-tail supplement can leave an explicit gap.
- Funding aggregation can conservatively invalidate many lifecycle statistics. Posted-event funding totals are not necessarily exact accruals inside a custom time interval.
- Spot executions/balances are visible but spot cost-basis PnL and token-to-USD historical fee conversion are not implemented.
- Current queried-DEX account scope is not full portfolio historical capital. DEXs absent from returned fills may be undiscovered. Current leverage cannot prove repeated historical leverage use.
- No validated percentage return series, Sharpe/Sortino/Calmar, composite trader score, or psychological diagnosis. Radar requires three available dimensions and can show an honest empty state.
- Equity is exchange-sampled. PnL charts show bounded real samples; daily drawdown misses intraday extremes. Active-day consistency is not calendar return consistency.
- Optional AI is evidence selection/prioritization, not unconstrained narrative generation; live provider verification requires a key. The no-key path works normally.
- No archive/indexer, hosted public demo, distributed quota, authentication or internet-scale load certification is included. Single-worker limits require an ingress/shared limiter before scaling.

## Security and privacy

Read-only public analytics. No seed phrases, private keys, signatures or exchange actions. Request validation, bounded workloads, fixed upstream destination, parameterized SQLite, escaped reports and formula-safe CSV are included. Model credentials stay server-side. Public addresses are stored in the local cache; browser fonts may load from Google Fonts. See [SECURITY.md](SECURITY.md).

## Roadmap

- Verified archive/indexer adapter with source provenance and gap reconciliation.
- Cash-flow-aware account-scope reconciliation and tested time-weighted return series.
- Precise funding interval attribution and market-specific settlement currencies.
- Durable background collection jobs and shared rate budgets for multi-user hosting.
- Independently cross-checked performance benchmarks and broader accessibility coverage.

## Contributing and license

Read [CONTRIBUTING.md](CONTRIBUTING.md), propose a focused change, and include evidence and tests. Released under the [MIT License](LICENSE). See [CHANGELOG.md](CHANGELOG.md).

## Disclaimer

For research and education. Observations and heuristic scores are limited by available data and model assumptions; they do not guarantee future returns or establish a trader's intent, competence or psychological state. This project is independent and is not affiliated with or endorsed by Hyperliquid.
