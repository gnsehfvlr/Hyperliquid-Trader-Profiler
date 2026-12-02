# Architecture and operations

```mermaid
flowchart LR
    User[Browser / wallet address] --> Next[Next.js App Router]
    Next --> Proxy[Same-origin bounded API proxy]
    Proxy --> API[FastAPI / Pydantic]
    API --> Cache[(SQLite snapshots and analyses)]
    API --> Collector[Read-only HTTP collector]
    Collector --> HL[Hyperliquid Mainnet info]
    API --> Engine[Decimal reconstruction and analytics]
    Engine --> Evidence[Behavior and heuristic scores]
    Evidence --> AI[Optional AI evidence selection]
    Engine --> Reports[HTML / PDF / JSON / CSV]
    Engine --> Charts[ECharts client visualization]
```

```mermaid
flowchart TD
    F[Time-paginated fills plus latest fill tail] --> D[Identity deduplication]
    D --> V[Finite Decimal schema validation]
    V --> P[Partition by exact market / DEX]
    P --> L[Position lifecycle reconstruction]
    Funding[Signed funding records] --> L
    L --> C{Complete and fully inside period?}
    C -->|Yes| Metrics[Trade ratios / holding style / streaks]
    C -->|No| Disclosure[Incomplete records with reasons]
    V --> Observed[Selected-fill accounting]
    Funding --> Observed
    Metrics --> UI[Evidence-led dashboard and exports]
    Disclosure --> UI
    Observed --> UI
    Ledger[Non-funding ledger] --> Separate[Separate capital movement view]
    Separate --> UI
```

## Repository map

- `backend/profiler/collector.py`: allowlisted Mainnet info endpoint, inclusive pagination, deduplication, weighted pacing, retries and optional endpoint failure reporting.
- `models.py`: wallet/fill validation and Decimal lifecycle models.
- `reconstruction.py`: split/scale/flip lifecycle accounting and completeness.
- `analytics.py`: periods, populations, accounting, evidence, scores, chart series.
- `storage.py`: bounded raw snapshot cache and separately stored reconstructed analysis payloads.
- `intelligence.py`: optional schema/evidence-gated model adapter.
- `reports.py`: escaped standalone HTML, bounded PDF, JSON and CSV.
- `api.py`: OpenAPI, request bounds, concurrency and collection timeout.
- `frontend/app`: landing and dashboard, scoped API proxy.
- `frontend/components/Chart.tsx`: lazily loaded SVG ECharts with resize/disposal handling.
- `tests/e2e`: explicitly synthetic deterministic browser fixtures; runtime never imports them.
- `scripts/validate_live.py`: separate Mainnet validation and independent arithmetic.

## Bounded workloads

Single API worker, two collection/analysis slots, shared upstream request lock. Upstream pacing targets approximately 900 weighted units/minute, below the documented shared-IP budget of 1,200. Each request gets a 25-second network timeout, at most four attempts and exponential backoff; 429/5xx are retried. Analysis requests have a 180-second wall-clock limit; Next's proxy allows 190 seconds. Heavy wallets can time out. Optional endpoint failures retain explicit partial-data warnings.

At most 12 fill-history pages plus the latest 2,000-fill tail; funding and ledger at most 40 pages each. Full equal-timestamp saturation stops without advancing by one millisecond. The latest tail can leave a history gap; gap-crossing lifecycles are excluded. Nothing silently reconstructs missing executions. This is bounded research software, not an archive.

SQLite retains up to 100 raw wallet snapshots and 100 parameterized analysis payloads. The default freshness TTL is 300 seconds. Stored reports can reproduce the previously generated wallet/start/end analysis while it remains retained. This is a local cache, not a lifetime event warehouse. Public addresses are stored; operators should manage retention and disk access accordingly.

Request bodies are bounded to 8 KiB at both proxy and API. The API limits 30 requests/minute per directly observed client address and bounds its rate map to 10,000 entries. **The Next proxy appears as one client**: the application limit is effectively shared by visitors. For multi-user production deploy an ingress with real per-client limiting, authentication if desired, and a shared upstream quota; do not simply add independent Uvicorn workers behind one IP. Forwarded-IP headers are deliberately not trusted by the application.

## Deployment

The provided Docker Compose deployment runs two non-root containers and a persistent SQLite volume. Ports bind to loopback by default. Place a TLS reverse proxy in front of the frontend for public hosting; keep FastAPI internal. Set the explicit CORS allowlist and optional model credentials only on the backend. Configure request timeout ≥190 seconds and bounded concurrency at ingress. The app does not ship a managed-hosting URL or assume hosting credentials. Cloudflare Worker-only hosting is not compatible with the Python/report-generation backend.

`docker compose up --build -d --wait` starts both health-checked services. `docker compose down` stops them and preserves data. `docker compose down -v` explicitly deletes cached data; do not use it unless that is intended.

Backups are optional for reproducibility, not required to reconstruct fresh public data. Copy SQLite only while writes are stopped or use SQLite's backup API. Refreshes are user-triggered; there are no background trading jobs and no signing or exchange-action endpoints.

## Technology choices

Next.js 16 / React 19 / TypeScript 6, FastAPI/Pydantic 2, direct REST via HTTPX, Python 3.14, Decimal, SQLite, ECharts 6, ReportLab, Pytest, Vitest, Playwright. Direct REST keeps request semantics inspectable and avoids importing trading/signing SDK paths. NumPy/Pandas are unnecessary for bounded Decimal bookkeeping. Custom CSS and inline SVG branding keep the visual system small without a large component stack. Runtime versions are locked in `requirements.lock` and `frontend/package-lock.json`. Container Node 24 and Python 3.14 builds are tested.
