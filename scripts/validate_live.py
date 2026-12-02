"""Explicit live validation; records observations, never calls them lifetime truth."""

import asyncio
import hashlib
import json
import sys
import time
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from profiler.analytics import analyze
from profiler.collector import Collector
from profiler.storage import Store

WALLETS = [
    "0x85ecf584f25db6f146718b86d493e33c5af72052",
    "0xf5d81a135f756ca16544e53c20fc20643ec3ad53",
    "0x4e23288cee4960f9f962195c22948e4bc7ae20c3",
    "0x66f889094739dbb7d20aa60f645acd88feba75a9",
    "0x91fd6db0942ae997db40f0b42049714adb359841",
    "0x343c81518fc398136db0355ad1a9c5b66512d363",
    "0x7299b18b688212b06bbb638612371e0542c6be30",
    "0x0000000000000000000000000000000000000000",
    "0x000000000000000000000000000000000000bEEF",
]


async def main():
    store, collector = Store(), Collector()
    results = []
    for wallet in WALLETS:
        started = time.monotonic()
        try:
            snap = store.get(wallet, 86400)
            if snap is None:
                snap = await collector.collect(wallet)
                store.put(wallet, snap)
            data = analyze(snap)
            fills = [
                f
                for f in data["fills"]
                if not f["coin"].startswith("@") and "/" not in f["coin"] and f["dir"] not in ["Buy", "Sell"]
            ]
            # Independent ledger arithmetic, compared with the production engine.
            gross = sum((Decimal(f["closedPnl"]) for f in fills), Decimal(0))
            fee = sum((Decimal(f["fee"]) for f in fills if f["feeToken"] == "USDC"), Decimal(0))
            unique = len({(f["coin"], f["tid"]) for f in data["fills"]}) == len(data["fills"])
            assert gross == data["metrics"]["realized_pnl"]
            assert fee == data["metrics"]["trading_fees"]
            assert unique
            all_trades = data["trades"]
            assert sum((Decimal(t["gross_pnl"]) for t in all_trades), Decimal(0)) == gross
            assert abs(sum((Decimal(t["fees"]) for t in all_trades), Decimal(0)) - fee) < Decimal(".0000000001")
            row = {
                "wallet": wallet,
                "status": "passed",
                "snapshot_time": snap["updated"],
                "elapsed_seconds": round(time.monotonic() - started, 2),
                "fills": len(data["fills"]),
                "perp_fills": len(fills),
                "eligible_trades": data["metrics"]["total_trades"],
                "incomplete_trades": data["coverage"]["incomplete_trades"],
                "gross_pnl": str(gross),
                "fees": str(fee),
                "net_pnl": str(data["metrics"]["net_pnl"]),
                "duplicate_free": unique,
                "warnings": data["warnings"],
                "endpoint_status": snap["endpoint_status"],
                "sha256": hashlib.sha256(json.dumps(snap, sort_keys=True).encode()).hexdigest(),
            }
            print(json.dumps(row), flush=True)
            results.append(row)
            Path("artifacts").mkdir(exist_ok=True)
            from fastapi.encoders import jsonable_encoder

            Path(f"artifacts/{wallet}.json").write_text(
                json.dumps(jsonable_encoder(data, custom_encoder={Decimal: str}))
            )
        except Exception as exc:
            row = {"wallet": wallet, "status": "failed", "error": type(exc).__name__ + ": " + str(exc)}
            print(json.dumps(row), flush=True)
            results.append(row)
    Path("docs/validation-live.json").write_text(
        json.dumps(
            {
                "source": "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard",
                "note": "First five addresses sampled from official public leaderboard. Zero address includes system settlement records; beef address probes empty history. Independent arithmetic on API data; not independently audited account returns.",
                "results": results,
            },
            indent=2,
        )
        + "\n"
    )
    if any(r["status"] == "failed" for r in results):
        sys.exit(1)


asyncio.run(main())
