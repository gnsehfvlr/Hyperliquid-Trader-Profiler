# Contributing

Contributions that improve accounting correctness and honest uncertainty are especially welcome.

1. Open an issue describing a reproducible problem or scoped proposal. Include the selected period, public wallet (only if you intend to publish it), endpoint coverage and expected arithmetic.
2. Create a branch. Install from `requirements.lock` and `frontend/package-lock.json`.
3. Keep collector, lifecycle accounting, behavior and explanation logic separate. Use Decimal for money. Do not add production fixture fallback.
4. Add a small independently hand-calculable test for accounting changes. Include flips, partial exits, incomplete initial positions and fee/funding signs where relevant.
5. Run `ruff check backend scripts`, `mypy backend/profiler`, `pytest`, frontend lint/typecheck/test/build and Playwright. Use live validation deliberately; do not put exchange availability in deterministic PR CI.
6. Document changed populations, formulas, minimum samples and limitations. Attach actual screenshots for visual changes. Never substitute mock data screenshots for live validation evidence.
7. Submit a PR explaining the problem, resulting behavior, validation and remaining uncertainty.

Synthetic fixtures belong under tests and must be labeled. Do not commit environment files, private keys, access tokens, local databases, or user-specific private annotations. All contributions are under MIT. Be respectful, review claims against evidence, and report security issues privately as described in SECURITY.md.
