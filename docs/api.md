# HTTP API

Interactive schema: `http://localhost:8000/docs`. Machine schema: `/openapi.json`. Frontend-origin routes are proxied under `/api`.

## Analyze

```bash
curl http://localhost:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"wallet":"0xf5d81a135f756ca16544e53c20fc20643ec3ad53","start":0,"refresh":false}'
```

`POST /api/analyze`: required exact `0x` + 40 hex wallet; optional inclusive UTC millisecond `start` (default 0), `end` (default collection time), `refresh` (default false). Unknown request fields are rejected. End cannot exceed now by more than one minute; start must not exceed end. A fresh request may take up to 180 seconds. Responses carry the effective period and actual collection time.

Response fields: wallet, updated, period, coverage, metrics, styles, scores, behaviors, warnings, trades, fills, positions, equity, pnl_series, daily, assets, activity, streaks, spot, orders, ledger. Exact financial values are decimal **strings**; unavailable values are null. Timestamps are integer milliseconds. Activity is a Monday-first 7×24 UTC fill-count matrix. Metrics populations are described in [methodology](methodology.md).

Coverage includes first/last selected fill, collected/selected counts, eligible/incomplete trades, invalid fill count, source, confidence and endpoint status. It is not proof that all intermediate history was captured. Read warnings and each lifecycle's reasons.

## Intelligence

`POST /api/insights` accepts the same body. Returns `mode`, `assessment`, `findings`, and `notice`. Without AI credentials the result is deterministic. When credentials are configured only validated evidence selections are accepted.

## Reports

`GET /api/report/{wallet}?format=html&start=0&end=<milliseconds>`

Formats: `html`, `pdf`, `json`, `csv` (lifecycles), `fills` (execution CSV). Pass the effective dashboard `period` to retrieve its retained analysis. Download responses include an attachment filename. JSON includes all selected raw fills and observed orders/ledger. CSV values that might execute spreadsheet formulas are prefixed with an apostrophe, including negative numeric strings; remove that prefix deliberately when importing to a numeric analytics tool.

## Errors and limits

| Status | Meaning |
|---|---|
| 413 | Request body exceeds 8 KiB |
| 422 | Invalid address, date range, format or request schema |
| 429 | Application request quota exceeded; `Retry-After: 60` |
| 502 | Upstream data cannot be safely analyzed |
| 503 | Upstream unavailable, rate-limited, timed out, or backend unreachable |

Upstream errors do not return credentials or raw provider exception bodies. `GET /health` reports process readiness only; it does not claim current Mainnet reachability.

## Upstream coverage

| Info type | Use | Important limit |
|---|---|---|
| `userFills` | Latest execution tail | Recent response, not full lifetime |
| `userFillsByTime` | History walk with inclusive overlap | Documented 2,000/response, most recent 10,000; actual observations can differ |
| `userFunding` | Signed posted funding | Time pagination; historical aggregation can prevent lifecycle attribution |
| `userNonFundingLedgerUpdates` | Deposits, withdrawals, transfers | Exposed independently; complex flows are not guessed into returns |
| `clearinghouseState` | Current margin and positions | Base DEX and up to 20 DEXs observed in returned fills, not all undiscovered DEXs |
| `portfolio` | Account equity series | Sampled exchange history; not an independently verified return series |
| `historicalOrders` | Trigger-order evidence | At most 2,000 latest orders; no invented earlier orders |
| `spotClearinghouseState` | Current raw balances | No spot trade PnL or historical FX conversion |
| `spotMeta` | Captured market metadata | Raw spot IDs remain explicit in executions |
| `metaAndAssetCtxs` | Captured current market metadata | Current context is not applied retroactively |

Official sources: [Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint), [limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits), [official Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk). No third-party indexer/archive is connected.
