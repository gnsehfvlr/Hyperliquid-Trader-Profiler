# Hyperliquid Trader Profiler v1.0.0

An open-source, self-hostable research platform for understanding Hyperliquid trading performance and observed behavior.

## Included

- Read-only Mainnet collection, weighted request pacing, inclusive pagination, latest-fill tail, bounded SQLite caches and explicit gap/partial-data disclosures.
- Decimal long/short lifecycle reconstruction, partial exits, scaling, flips, fee allocation, conservative funding attribution and independent cost-basis checks.
- Distinct selected-fill PnL and eligible complete-trade statistics; transparent behavioral evidence and gated heuristic scores.
- Responsive Next.js/ECharts dashboard, UTC filters, trade search/details, raw fills, current positions, same-period comparison, report previews and actual screenshots.
- HTML/PDF/JSON/CSV exports and an optional OpenAI-compatible evidence-prioritization module with no-key fallback.
- MIT license, English documentation, Docker Compose and deterministic/live GitHub Actions workflows.

## Verified

- 71 backend tests passed; 93% statement coverage.
- 7 frontend unit tests and 12 desktop/mobile browser tests passed.
- Mainnet arithmetic/schema validation on 9 addresses; observed incomplete data remains disclosed.
- 9 real UI screenshots and 4 report formats downloaded; additional uncached Docker browser flow verified.
- Production build, both container builds, clean-checkout startup, lint/type checks and dependency audits passed.
- Initial implementation GitHub CI: https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler/actions/runs/46883804775

## Important scope

This release does not claim verified lifetime history or independently audited trading skill. Funding aggregation, history limits and undiscovered DEXs can reduce completeness. Spot cost-basis PnL, cash-flow-adjusted percentage returns, Sharpe/Sortino/Calmar and an overall trader score are not supplied. Current leverage is not historical leverage. The optional AI provider was not live-tested with credentials; deterministic fallback and schema rejection were tested. No public hosted demo is included.

## Run

```bash
git clone https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler.git
cd Hyperliquid-Trader-Profiler
cp .env.example .env
docker compose up --build
```

Open http://localhost:3000. See README and docs/validation.md for exact methods, results and limitations.
