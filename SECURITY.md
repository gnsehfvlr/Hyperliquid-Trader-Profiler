# Security policy

## Supported version

Security fixes target the latest released 1.x version. This is read-only analytics: no private keys, seed phrases, signatures, orders, or funds transfers are required or accepted.

## Reporting

Use GitHub's **Security → Report a vulnerability** for this repository when available. If private reporting is unavailable, contact the repository owner through their GitHub profile before sharing exploit details publicly. Do not place credentials, sensitive wallet annotations or active exploit payloads in public issues.

Include the affected commit, attack prerequisites, reproduction, expected property and observed impact. Dependency scanner findings should include advisory identifiers and reachable usage when known.

## Trust boundaries

- Browser input: validate wallet syntax, bound request bodies, reject arbitrary upstream paths and URLs.
- Hyperliquid: schema-check financial fills, finite Decimal arithmetic, retain incomplete-data warnings. Upstream schema changes can invalidate results.
- AI provider: operator-controlled URL/key, server-only credentials, timeout, strict JSON selection and allowed evidence IDs. Model-written numeric claims never reach the user.
- Reports: escape HTML, restrictive standalone report CSP, plain ReportLab output (no remote image fetching), formula-safe CSV exports.
- Storage: parameterized SQLite queries, bounded retained snapshots/analyses, no executable data.
- Deployment: non-root containers, dropped capabilities, loopback-bound ports, no signing tools. Application logs do not include model credentials or provider response bodies.

## Operator responsibilities

Use HTTPS at ingress, explicit CORS origins and an appropriate per-client quota. The bundled single-worker limiter is in-process and sees Next.js as a shared client; it is not a distributed abuse-prevention service. Run one coordinated collector per upstream IP or introduce a shared quota. Protect the SQLite volume and environment file. The default cache retains public wallet addresses. External Google Fonts requests occur in the browser; system fonts are the fallback.

The dependency and common-secret checks in CI are defenses, not a claim of a comprehensive third-party security audit. No independently audited security certification is claimed. Report and PDF generation are bounded by collected history and application concurrency; internet-scale deployment requires workload monitoring and infrastructure-level controls.
